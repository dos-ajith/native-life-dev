from typing import Any
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import FarmVerificationMessages
from app.core.storage import delete_private_document, save_farm_document
from app.core.timezone import naive_app_now
from app.models.farm_verification import FarmVerification, FarmVerificationFile
from app.models.notification import NotificationType
from app.models.seller_verification import SellerVerificationStatus
from app.models.user import User
from app.models.verification_document_requirement import (
    VerificationDocumentRequirement,
    VerificationPurpose,
)
from app.repositories.farm_verification_repository import FarmVerificationRepository
from app.repositories.spatial import point_from_coordinates
from app.repositories.user_repository import UserRepository
from app.schemas.farm_verification import (
    FarmVerificationFileRead,
    FarmVerificationItem,
    FarmVerificationRead,
    FarmVerificationWrite,
)
from app.schemas.verification_document import VerificationDocumentRead
from app.schemas.verification_submission import FarmSubmission
from app.services.activity_log_service import ActivityLogService
from app.services.delivery_partner_scope import DeliveryPartnerScope
from app.services.notification_service import NotificationService
from app.services.verification_document_rules import (
    VerificationDocumentRules,
    described_items,
    missing_documents,
)
from app.services.verification_files import VerificationFileBatch

ENTITY_TYPE = "farm_verification"
DEFAULT_FILE_NAME = "file"


def _stored_file(
    document_key: str, file: UploadFile, batch: VerificationFileBatch
) -> FarmVerificationFile:
    storage_path, content_type, size_bytes = batch.save(save_farm_document, file)
    return FarmVerificationFile(
        document_key=document_key,
        file_name=file.filename or DEFAULT_FILE_NAME,
        content_type=content_type,
        file_size_bytes=size_bytes,
        storage_path=storage_path,
    )


def _uploaded_keys(verification: FarmVerification) -> list[str | None]:
    return [item.document_key for item in verification.files]


def _missing_items(
    verification: FarmVerification, documents: list[VerificationDocumentRequirement]
) -> list[FarmVerificationItem]:
    missing = []
    if verification.location is None:
        missing.append(FarmVerificationItem.LOCATION)
    if documents:
        missing.append(FarmVerificationItem.DOCUMENT)
    return missing


def _read(
    verification: FarmVerification, requirements: list[VerificationDocumentRequirement]
) -> FarmVerificationRead:
    absent = missing_documents(requirements, _uploaded_keys(verification))
    return FarmVerificationRead(
        status=verification.status,
        latitude=verification.latitude,
        longitude=verification.longitude,
        required_documents=[VerificationDocumentRead.model_validate(i) for i in requirements],
        documents=[FarmVerificationFileRead.model_validate(i) for i in verification.files],
        missing=_missing_items(verification, absent),
        missing_documents=[item.key for item in absent],
        review_note=verification.review_note,
        submitted_at=verification.submitted_at,
    )


class FarmVerificationService:
    def __init__(self, db: Session) -> None:
        self._verifications = FarmVerificationRepository(db)
        self._documents = VerificationDocumentRules(db, VerificationPurpose.FARM)
        self._users = UserRepository(db)
        self._activity_logs = ActivityLogService(db)
        self._notifications = NotificationService(db)
        self._scope = DeliveryPartnerScope(db)

    def get_mine(self, actor: User) -> FarmVerificationRead:
        verification = self._verifications.get_by_user(actor.id)
        shown = verification or FarmVerification(status=SellerVerificationStatus.UNSUBMITTED)
        return _read(shown, self._documents.requirements())

    def save_location(self, payload: FarmVerificationWrite, actor: User) -> FarmVerificationRead:
        verification = self._editable(actor)
        verification.location = point_from_coordinates(payload.latitude, payload.longitude)
        self._verifications.commit()
        self._verifications.refresh(verification)
        self._log(ActivityAction.FARM_VERIFICATION_SAVED, verification, actor)
        return _read(verification, self._documents.requirements())

    def add_file(
        self, document_key: str, file: UploadFile, actor: User, private_upload_dir: str
    ) -> FarmVerificationRead:
        verification = self._editable(actor)
        self._documents.ensure_can_add(document_key, file, _uploaded_keys(verification))
        batch = VerificationFileBatch(private_upload_dir)
        saved = _stored_file(document_key, file, batch)
        verification.files.append(saved)
        try:
            self._verifications.commit()
        except Exception:
            batch.discard_saved()
            raise
        self._log(
            ActivityAction.FARM_VERIFICATION_FILE_ADDED,
            verification,
            actor,
            {"file_id": str(saved.id), "document_key": document_key},
        )
        return _read(verification, self._documents.requirements())

    def get_file(self, file_id: UUID, actor: User) -> FarmVerificationFile:
        return self._file_of(self._verifications.get_by_user(actor.id), file_id)

    def delete_file(self, file_id: UUID, actor: User) -> FarmVerificationRead:
        verification = self._editable(actor)
        file = self._file_of(verification, file_id)
        storage_path = file.storage_path
        verification.files.remove(file)
        self._verifications.commit()
        delete_private_document(storage_path)
        self._log(
            ActivityAction.FARM_VERIFICATION_FILE_REMOVED,
            verification,
            actor,
            {"file_id": str(file_id)},
        )
        return _read(verification, self._documents.requirements())

    def submit(self, actor: User) -> FarmVerificationRead:
        verification = self._editable(actor)
        is_resubmission = self._mark_submitted(verification)
        self._verifications.commit()
        self.announce_submission(verification, actor, is_resubmission)
        return _read(verification, self._documents.requirements())

    def stage_submission(
        self, submission: FarmSubmission, actor: User, batch: VerificationFileBatch
    ) -> tuple[FarmVerification, bool]:
        verification = self._editable(actor)
        self._documents.ensure_can_replace(submission.documents)
        if submission.location is not None:
            verification.location = point_from_coordinates(
                submission.location.latitude, submission.location.longitude
            )
        replaced = [
            item for item in verification.files if item.document_key in submission.documents
        ]
        batch.replace(item.storage_path for item in replaced)
        for item in replaced:
            verification.files.remove(item)
        for key, files in submission.documents.items():
            verification.files.extend(_stored_file(key, file, batch) for file in files)
        return verification, self._mark_submitted(verification)

    def announce_submission(
        self, verification: FarmVerification, actor: User, is_resubmission: bool
    ) -> None:
        self._log(
            ActivityAction.FARM_VERIFICATION_SUBMITTED,
            verification,
            actor,
            {"is_resubmission": is_resubmission},
        )
        self._notifications.notify_verification_submitted(
            actor,
            NotificationType.FARM_VERIFICATION_SUBMITTED,
            ENTITY_TYPE,
            verification.id,
            self._scope.native_admin_of(actor.id),
        )

    def _mark_submitted(self, verification: FarmVerification) -> bool:
        absent = missing_documents(self._documents.requirements(), _uploaded_keys(verification))
        missing = _missing_items(verification, absent)
        if missing:
            raise BusinessRuleError(
                FarmVerificationMessages.INCOMPLETE.format(
                    items=described_items(missing, FarmVerificationItem.DOCUMENT, absent)
                )
            )
        is_resubmission = verification.status == SellerVerificationStatus.NEEDS_CHANGE
        verification.status = SellerVerificationStatus.PENDING
        verification.review_note = None
        verification.submitted_at = naive_app_now()
        return is_resubmission

    def _editable(self, actor: User) -> FarmVerification:
        self._users.lock(actor)
        verification = self._verifications.get_by_user_for_update(actor.id)
        if verification is None:
            return self._verifications.add(FarmVerification(user_id=actor.id))
        if verification.status == SellerVerificationStatus.PENDING:
            raise ConflictError(FarmVerificationMessages.ALREADY_PENDING)
        if verification.status == SellerVerificationStatus.APPROVED:
            raise ConflictError(FarmVerificationMessages.ALREADY_APPROVED)
        return verification

    @staticmethod
    def _file_of(verification: FarmVerification | None, file_id: UUID) -> FarmVerificationFile:
        files = verification.files if verification is not None else []
        file = next((item for item in files if item.id == file_id), None)
        if file is None:
            raise NotFoundError(FarmVerificationMessages.FILE_NOT_FOUND)
        return file

    def _log(
        self,
        action: str,
        verification: FarmVerification,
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
