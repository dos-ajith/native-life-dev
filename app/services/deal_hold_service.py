from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError
from app.core.messages import DealMessages
from app.models.deal import Deal, DealStatus
from app.models.deal_hold import DealHold
from app.models.notification import NotificationType
from app.models.user import User
from app.repositories.deal_hold_repository import DealHoldRepository
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.deal_repository import DealRepository
from app.schemas.deal import DealRead
from app.schemas.deal_hold import DealHoldRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import get_deal
from app.services.deal_expiry_service import deal_clock_now
from app.services.deal_hold_policy import DealHoldPolicy
from app.services.notification_service import NotificationService

ENTITY_TYPE = "deal"


class DealHoldService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._holds = DealHoldRepository(db)
        self._invitations = DealInvitationRepository(db)
        self._policy = DealHoldPolicy(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def hold(self, deal_id: UUID, actor: User, reason: str) -> DealRead:
        deal = get_deal(self._deals, deal_id)
        role_name = self._policy.holder_role_name(deal, actor)
        if not self._deals.transition(deal.id, DealStatus.PUBLISHED, DealStatus.ON_HOLD):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_HOLDABLE)
        hold = self._holds.add(
            DealHold(deal_id=deal.id, held_by=actor.id, held_by_role=role_name, reason=reason)
        )
        self._db.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DEAL_HELD,
            entity_type=ENTITY_TYPE,
            entity_id=deal.id,
            metadata={"hold_id": str(hold.id), "held_by_role": role_name, "reason": reason},
        )
        self._notify(deal, actor, NotificationType.DEAL_HELD, self._stakeholders(deal), reason)
        return DealRead.from_deal(get_deal(self._deals, deal.id), actor)

    def release(self, deal_id: UUID, actor: User) -> DealRead:
        deal = get_deal(self._deals, deal_id)
        hold = self._holds.get_active(deal.id)
        self._policy.ensure_can_release(deal, hold, actor)
        if deal.status != DealStatus.ON_HOLD or hold is None:
            raise ConflictError(DealMessages.NOT_ON_HOLD)
        released = self._deals.transition(deal.id, DealStatus.ON_HOLD, DealStatus.PUBLISHED)
        if not released or not self._holds.release(hold.id, actor.id, deal_clock_now()):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_ON_HOLD)
        self._db.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DEAL_HOLD_RELEASED,
            entity_type=ENTITY_TYPE,
            entity_id=deal.id,
            metadata={"hold_id": str(hold.id)},
        )
        recipients = self._stakeholders(deal)
        if hold.held_by is not None:
            recipients.add(hold.held_by)
        self._notify(deal, actor, NotificationType.DEAL_HOLD_RELEASED, recipients, None)
        return DealRead.from_deal(get_deal(self._deals, deal.id), actor)

    def list_history(self, deal_id: UUID, actor: User) -> list[DealHoldRead]:
        deal = get_deal(self._deals, deal_id)
        self._policy.ensure_can_view_history(deal, actor)
        return [DealHoldRead.from_hold(hold) for hold in self._holds.list_for_deal(deal.id)]

    def _stakeholders(self, deal: Deal) -> set[UUID]:
        recipients = {deal.created_by, *self._invitations.accepted_user_ids(deal.id)}
        if deal.business is not None:
            recipients.add(deal.business.owner_id)
        return recipients

    def _notify(
        self,
        deal: Deal,
        actor: User,
        type_: NotificationType,
        recipients: set[UUID],
        note: str | None,
    ) -> None:
        for recipient_id in recipients:
            self._notifications.notify_deal_event(
                recipient_id, actor, type_, deal.id, deal.name, note
            )
