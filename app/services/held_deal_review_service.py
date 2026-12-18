from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError
from app.core.messages import DealMessages
from app.models.deal import Deal, DealStatus
from app.models.notification import NotificationType
from app.models.user import User
from app.repositories.deal_repository import DealRepository
from app.schemas.deal import DealRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import get_deal
from app.services.deal_expiry_service import deal_clock_now
from app.services.notification_service import NotificationService

ENTITY_TYPE = "deal"


class HeldDealReviewService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def publish(self, deal_id: UUID, admin: User) -> DealRead:
        deal = self._held(deal_id)
        now = deal_clock_now()
        if deal.valid_until is not None and deal.valid_until <= now:
            raise BusinessRuleError(DealMessages.VALID_UNTIL_IN_PAST)
        if not self._deals.publish_held(deal.id, now):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_HELD_FOR_REVIEW)
        self._db.commit()
        self._log(admin, ActivityAction.DEAL_REVIEW_PUBLISHED, deal.id, {})
        self._notifications.notify_deal_event(
            deal.created_by, admin, NotificationType.DEAL_REVIEW_PUBLISHED, deal.id, deal.name
        )
        return DealRead.from_deal(get_deal(self._deals, deal.id), admin)

    def reject(self, deal_id: UUID, admin: User, reason: str) -> DealRead:
        deal = self._held(deal_id)
        if not self._deals.return_held_to_draft(deal.id):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_HELD_FOR_REVIEW)
        self._db.commit()
        self._log(admin, ActivityAction.DEAL_REVIEW_REJECTED, deal.id, {"reason": reason})
        self._notifications.notify_deal_event(
            deal.created_by,
            admin,
            NotificationType.DEAL_REVIEW_REJECTED,
            deal.id,
            deal.name,
            reason,
        )
        return DealRead.from_deal(get_deal(self._deals, deal.id), admin)

    def _held(self, deal_id: UUID) -> Deal:
        deal = get_deal(self._deals, deal_id)
        if deal.status != DealStatus.HELD_FOR_REVIEW:
            raise ConflictError(DealMessages.NOT_HELD_FOR_REVIEW)
        return deal

    def _log(self, admin: User, action: str, deal_id: UUID, metadata: dict[str, object]) -> None:
        self._activity_logs.log(
            actor=admin,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=deal_id,
            metadata=metadata,
        )
