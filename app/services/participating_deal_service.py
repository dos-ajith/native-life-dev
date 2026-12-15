from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError, NotFoundError
from app.core.messages import ParticipatingDealMessages
from app.core.timezone import naive_app_now
from app.models.deal import Deal, DealStatus
from app.models.notification import NotificationType
from app.models.user import User
from app.repositories.deal_repository import DealRepository
from app.schemas.deal import DealRead
from app.schemas.pagination import PaginationParams
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import get_deal, is_participating_owner
from app.services.notification_service import NotificationService

ENTITY_TYPE = "deal"


class ParticipatingDealService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_mine(
        self, owner: User, status: DealStatus | None, params: PaginationParams
    ) -> tuple[list[DealRead], int]:
        deals, total = self._deals.list_for_participating_owner(owner.id, status, params)
        return [DealRead.from_deal(deal, owner) for deal in deals], total

    def record_stock_received(self, deal_id: UUID, owner: User) -> DealRead:
        deal = self._participating_deal(deal_id, owner)
        if deal.stock_received_at is not None:
            raise ConflictError(ParticipatingDealMessages.STOCK_ALREADY_RECEIVED)
        if not self._deals.record_stock_received(deal.id, naive_app_now()):
            self._db.rollback()
            raise ConflictError(ParticipatingDealMessages.STOCK_NOT_EXPECTED)
        self._db.commit()
        self._activity_logs.log(
            actor=owner,
            action=ActivityAction.DEAL_STOCK_RECEIVED,
            entity_type=ENTITY_TYPE,
            entity_id=deal.id,
            metadata={"business_id": str(deal.participating_business_id)},
        )
        self._notifications.notify_deal_event(
            deal.created_by, owner, NotificationType.DEAL_STOCK_RECEIVED, deal.id, deal.name
        )
        return DealRead.from_deal(get_deal(self._deals, deal.id), owner)

    def _participating_deal(self, deal_id: UUID, owner: User) -> Deal:
        deal = self._deals.get_by_id(deal_id)
        if deal is None or not is_participating_owner(deal, owner):
            raise NotFoundError(ParticipatingDealMessages.NOT_FOUND)
        return deal
