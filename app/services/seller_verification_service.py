from collections.abc import Mapping
from typing import Any
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import SellerVerificationMessages
from app.core.storage import delete_private_document, save_seller_document
from app.core.timezone import naive_app_now
from app.models.notification import NotificationType
from app.models.payout_account import PayoutAccount
from app.models.seller_verification import (
    SellerVerification,
    SellerVerificationDocument,
    SellerVerificationStatus,
)
from app.models.user import User
from app.models.verification_document_requirement import (
    VerificationDocumentRequirement,
    VerificationPurpose,
)
from app.repositories.payout_repository import PayoutAccountRepository
from app.repositories.seller_verification_repository import SellerVerificationRepository
from app.repositories.spatial import point_from_coordinates
from app.repositories.user_repository import UserRepository
from app.schemas.seller_verification import (
    SellerVerificationDocumentRead,
    SellerVerificationItem,
    SellerVerificationRead,
    SellerVerificationWrite,
)
from app.schemas.verification_document import VerificationDocumentRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_eligibility_service import DealEligibilityService
from app.services.delivery_partner_scope import DeliveryPartnerScope
from app.services.notification_service import NotificationService
from app.services.payout_account_service import account_read
from app.services.verification_document_rules import (
    VerificationDocumentRules,
    described_items,
    missing_documents,
)
from app.services.verification_files import VerificationFileBatch

ENTITY_TYPE = "seller_verification"
DEFAULT_FILE_NAME = "document"


def _uploaded_keys(verification: SellerVerification) -> list[str | None]:
    return [item.document_key for item in verification.files]


def _stored_document(
    document_key: str, file: UploadFile, batch: VerificationFileBatch
) -> SellerVerificationDocument:
    storage_path, content_type, size_bytes = batch.save(save_seller_document, file)
    return SellerVerificationDocument(
        document_key=document_key,
        file_name=file.filename or DEFAULT_FILE_NAME,
        content_type=content_type,
        file_size_bytes=size_bytes,
        storage_path=storage_path,
    )


def _apply_details(verification: SellerVerification, payload: SellerVerificationWrite) -> None:
    verification.business_name = payload.business_name
    verification.address_line = payload.address_line
    verification.location = point_from_coordinates(payload.latitude, payload.longitude)


def _missing_items(
    verification: SellerVerification,
    account: PayoutAccount | None,
    documents: list[VerificationDocumentRequirement],
) -> list[SellerVerificationItem]:
    missing = []
    if not verification.has_details:
        missing.append(SellerVerificationItem.DETAILS)
    if documents:
        missing.append(SellerVerificationItem.DOCUMENT)
    if account is None:
        missing.append(SellerVerificationItem.PAYOUT_ACCOUNT)
    return missing


class SellerVerificationService:
    def __init__(self, db: Session) -> None:
        self._verifications = SellerVerificationRepository(db)
        self._documents = VerificationDocumentRules(db, VerificationPurpose.SELLER)
        self._users = UserRepository(db)
        self._payout_accounts = PayoutAccountRepository(db)
        self._eligibility = DealEligibilityService(db)
        self._activity_logs = ActivityLogService(db)
        self._notifications = NotificationService(db)
        self._scope = DeliveryPartnerScope(db)

    def get_mine(self, actor: User) -> SellerVerificationRead:
        return self._read(self._verifications.get_by_user(actor.id), actor)

    def save_details(self, payload: SellerVerificationWrite, actor: User) -> SellerVerificationRead:
        verification = self._editable(actor)
        _apply_details(verification, payload)
        self._verifications.commit()
        self._verifications.refresh(verification)
        self._log(ActivityAction.SELLER_VERIFICATION_SAVED, verification, actor)
        return self._read(verification, actor)

    def add_document(
        self, document_key: str, file: UploadFile, actor: User, private_upload_dir: str
    ) -> SellerVerificationRead:
        verification = self._editable(actor)
        self._documents.ensure_can_add(document_key, file, _uploaded_keys(verification))
        batch = VerificationFileBatch(private_upload_dir)
        document = _stored_document(document_key, file, batch)
        verification.files.append(document)
        try:
            self._verifications.commit()
        except Exception:
            batch.discard_saved()
            raise
        self._log(
            ActivityAction.SELLER_VERIFICATION_DOCUMENT_ADDED,
            verification,
            actor,
            {"document_id": str(document.id), "document_key": document_key},
        )
        return self._read(verification, actor)

    def get_document(self, document_id: UUID, actor: User) -> SellerVerificationDocument:
        return self._document_of(self._verifications.get_by_user(actor.id), document_id)

    def delete_document(self, document_id: UUID, actor: User) -> SellerVerificationRead:
        verification = self._editable(actor)
        document = self._document_of(verification, document_id)
        storage_path = document.storage_path
        verification.files.remove(document)
        self._verifications.commit()
        delete_private_document(storage_path)
        self._log(
            ActivityAction.SELLER_VERIFICATION_DOCUMENT_REMOVED,
            verification,
            actor,
            {"document_id": str(document_id)},
        )
        return self._read(verification, actor)

    def submit(self, actor: User) -> SellerVerificationRead:
        self._ensure_required(actor)
        verification = self._editable(actor)
        is_resubmission = self._mark_submitted(verification, actor)
        self._verifications.commit()
        self.announce_submission(verification, actor, is_resubmission)
        return self._read(verification, actor)

    def stage_submission(
        self,
        details: SellerVerificationWrite,
        files_by_key: Mapping[str, list[UploadFile]],
        actor: User,
        batch: VerificationFileBatch,
    ) -> tuple[SellerVerification, bool]:
        self._ensure_required(actor)
        verification = self._editable(actor)
        self._documents.ensure_can_replace(files_by_key)
        _apply_details(verification, details)
        replaced = [item for item in verification.files if item.document_key in files_by_key]
        batch.replace(item.storage_path for item in replaced)
        for document in replaced:
            verification.files.remove(document)
        for key, files in files_by_key.items():
            verification.files.extend(_stored_document(key, file, batch) for file in files)
        return verification, self._mark_submitted(verification, actor)

    def announce_submission(
        self, verification: SellerVerification, actor: User, is_resubmission: bool
    ) -> None:
        self._log(
            ActivityAction.SELLER_VERIFICATION_SUBMITTED,
            verification,
            actor,
            {"is_resubmission": is_resubmission},
        )
        self._notifications.notify_verification_submitted(
            actor,
            NotificationType.SELLER_VERIFICATION_SUBMITTED,
            ENTITY_TYPE,
            verification.id,
            self._scope.native_admin_of(actor.id),
        )

    def _ensure_required(self, actor: User) -> None:
        if self._eligibility.is_verified_promoter(actor):
            raise ConflictError(SellerVerificationMessages.NOT_REQUIRED)

    def _mark_submitted(self, verification: SellerVerification, actor: User) -> bool:
        absent = missing_documents(self._documents.requirements(), _uploaded_keys(verification))
        missing = _missing_items(verification, self._payout_accounts.personal(actor.id), absent)
        if missing:
            raise BusinessRuleError(
                SellerVerificationMessages.INCOMPLETE.format(
                    items=described_items(missing, SellerVerificationItem.DOCUMENT, absent)
                )
            )
        is_resubmission = verification.status == SellerVerificationStatus.NEEDS_CHANGE
        verification.status = SellerVerificationStatus.PENDING
        verification.review_note = None
        verification.submitted_at = naive_app_now()
        return is_resubmission

    def _editable(self, actor: User) -> SellerVerification:
        self._users.lock(actor)
        verification = self._verifications.get_by_user_for_update(actor.id)
        if verification is None:
            return self._verifications.add(SellerVerification(user_id=actor.id))
        if verification.status == SellerVerificationStatus.PENDING:
            raise ConflictError(SellerVerificationMessages.ALREADY_PENDING)
        if verification.status == SellerVerificationStatus.APPROVED:
            raise ConflictError(SellerVerificationMessages.ALREADY_APPROVED)
        return verification

    @staticmethod
    def _document_of(
        verification: SellerVerification | None, document_id: UUID
    ) -> SellerVerificationDocument:
        documents = verification.files if verification is not None else []
        document = next((item for item in documents if item.id == document_id), None)
        if document is None:
            raise NotFoundError(SellerVerificationMessages.DOCUMENT_NOT_FOUND)
        return document

    def _read(self, verification: SellerVerification | None, actor: User) -> SellerVerificationRead:
        account = self._payout_accounts.personal(actor.id)
        shown = verification or SellerVerification(status=SellerVerificationStatus.UNSUBMITTED)
        requirements = self._documents.requirements()
        absent = missing_documents(requirements, _uploaded_keys(shown))
        return SellerVerificationRead(
            is_required=not self._eligibility.is_verified_promoter(actor),
            status=shown.status,
            business_name=shown.business_name,
            address_line=shown.address_line,
            latitude=shown.latitude,
            longitude=shown.longitude,
            required_documents=[VerificationDocumentRead.model_validate(i) for i in requirements],
            documents=[
                SellerVerificationDocumentRead.model_validate(document) for document in shown.files
            ],
            payout_account=account_read(account) if account is not None else None,
            missing=_missing_items(shown, account, absent),
            missing_documents=[item.key for item in absent],
            review_note=shown.review_note,
            submitted_at=shown.submitted_at,
        )

    def _log(
        self,
        action: str,
        verification: SellerVerification,
        actor: User,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=verification.id,
            metadata=metadata,
        )
