from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)
from app.core.messages import VerificationReviewMessages
from app.models.farm_verification import FarmVerification
from app.models.notification import NotificationType
from app.models.seller_verification import SellerVerification, SellerVerificationStatus
from app.models.user import User
from app.repositories.verification_review_repository import VerificationReviewRepository
from app.schemas.pagination import PaginationParams
from app.services.activity_log_service import ActivityLogService
from app.services.authorization_service import is_super_admin
from app.services.delivery_partner_scope import DeliveryPartnerScope
from app.services.farm_verification_service import ENTITY_TYPE as FARM_ENTITY_TYPE
from app.services.notification_service import NotificationService
from app.services.seller_verification_service import ENTITY_TYPE as SELLER_ENTITY_TYPE


@dataclass(frozen=True)
class VerificationKind[VerificationT: (SellerVerification, FarmVerification)]:
    model: type[VerificationT]
    entity_type: str
    approved_action: str
    change_requested_action: str
    approved_notification: NotificationType
    needs_change_notification: NotificationType


SELLER_VERIFICATION = VerificationKind(
    model=SellerVerification,
    entity_type=SELLER_ENTITY_TYPE,
    approved_action=ActivityAction.SELLER_VERIFICATION_APPROVED,
    change_requested_action=ActivityAction.SELLER_VERIFICATION_CHANGE_REQUESTED,
    approved_notification=NotificationType.SELLER_VERIFICATION_APPROVED,
    needs_change_notification=NotificationType.SELLER_VERIFICATION_NEEDS_CHANGE,
)
FARM_VERIFICATION = VerificationKind(
    model=FarmVerification,
    entity_type=FARM_ENTITY_TYPE,
    approved_action=ActivityAction.FARM_VERIFICATION_APPROVED,
    change_requested_action=ActivityAction.FARM_VERIFICATION_CHANGE_REQUESTED,
    approved_notification=NotificationType.FARM_VERIFICATION_APPROVED,
    needs_change_notification=NotificationType.FARM_VERIFICATION_NEEDS_CHANGE,
)


class VerificationReviewService[VerificationT: (SellerVerification, FarmVerification)]:
    def __init__(self, db: Session, kind: VerificationKind[VerificationT]) -> None:
        self._kind: VerificationKind[VerificationT] = kind
        self._verifications: VerificationReviewRepository[VerificationT] = (
            VerificationReviewRepository(db, kind.model)
        )
        self._scope = DeliveryPartnerScope(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_for_review(
        self, status: SellerVerificationStatus, params: PaginationParams, reviewer: User
    ) -> tuple[list[VerificationT], int]:
        return self._verifications.list_submitted(status, params, self._jurisdiction(reviewer))

    def get(self, verification_id: UUID, reviewer: User) -> VerificationT:
        verification = self._verifications.get_submitted(
            verification_id, self._jurisdiction(reviewer)
        )
        if verification is None:
            raise NotFoundError(VerificationReviewMessages.NOT_FOUND)
        return verification

    def approve(self, verification_id: UUID, reviewer: User) -> VerificationT:
        verification = self._pending(verification_id, reviewer)
        verification.status = SellerVerificationStatus.APPROVED
        self._verifications.commit()
        self._log(self._kind.approved_action, verification, reviewer)
        self._notifications.notify_verification_decided(
            verification.user_id,
            reviewer,
            self._kind.approved_notification,
            self._kind.entity_type,
            verification.id,
        )
        return verification

    def request_change(
        self, verification_id: UUID, review_note: str, reviewer: User
    ) -> VerificationT:
        verification = self._pending(verification_id, reviewer)
        verification.status = SellerVerificationStatus.NEEDS_CHANGE
        verification.review_note = review_note
        self._verifications.commit()
        self._log(self._kind.change_requested_action, verification, reviewer)
        self._notifications.notify_verification_decided(
            verification.user_id,
            reviewer,
            self._kind.needs_change_notification,
            self._kind.entity_type,
            verification.id,
            review_note,
        )
        return verification

    def _pending(self, verification_id: UUID, reviewer: User) -> VerificationT:
        verification = self.get(verification_id, reviewer)
        if verification.user_id == reviewer.id:
            raise AuthorizationError(VerificationReviewMessages.CANNOT_REVIEW_OWN)
        self._verifications.lock(verification)
        if verification.status != SellerVerificationStatus.PENDING:
            raise ConflictError(VerificationReviewMessages.NOT_PENDING)
        return verification

    def _jurisdiction(self, reviewer: User) -> UUID | None:
        if is_super_admin(reviewer):
            return None
        village_id = self._scope.village_of(reviewer)
        if village_id is None:
            raise BusinessRuleError(VerificationReviewMessages.JURISDICTION_NOT_SET)
        return village_id

    def _log(self, action: str, verification: VerificationT, reviewer: User) -> None:
        self._activity_logs.log(
            actor=reviewer,
            action=action,
            entity_type=self._kind.entity_type,
            entity_id=verification.id,
            metadata={"seller_id": str(verification.user_id)},
        )
