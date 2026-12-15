from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)
from app.core.messages import DealMessages
from app.core.permissions import RoleSlug
from app.models.deal import Deal, DealStatus
from app.models.offer import OfferKind
from app.models.order import DeliveryOption
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.deal_repository import DealRepository
from app.repositories.offer_repository import OfferRepository
from app.schemas.deal import DealRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import DealAccessPolicy, get_deal
from app.services.deal_expiry_service import deal_clock_now
from app.services.notification_service import NotificationService

ENTITY_TYPE = "deal"


class DealReviewService:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._invitations = DealInvitationRepository(db)
        self._offers = OfferRepository(db)
        self._access = DealAccessPolicy(db)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def set_route_delivery(self, deal_id: UUID, enabled: bool, actor: User) -> DealRead:
        deal = self._get_in_review(deal_id, actor)
        if not self._deals.lock_in_review(deal.id):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_IN_REVIEW)
        self._db.refresh(deal, ["delivery_options"])
        current = list(deal.delivery_options)
        if (DeliveryOption.ROUTE.value in current) != enabled:
            chosen = self._with_route(current, enabled)
            deal.delivery_options = chosen
            self._db.commit()
            self._log(
                actor,
                ActivityAction.DEAL_DELIVERY_OPTIONS_CHANGED,
                deal.id,
                {"from": current, "to": chosen},
            )
        return DealRead.from_deal(get_deal(self._deals, deal.id), actor)

    def publish(self, deal_id: UUID, actor: User) -> DealRead:
        deal = self._get_in_review(deal_id, actor)
        if self._is_awaiting_business(deal):
            raise ConflictError(DealMessages.AWAITING_BUSINESS)
        now = deal_clock_now()
        if deal.valid_until is not None and deal.valid_until <= now:
            raise BusinessRuleError(DealMessages.VALID_UNTIL_IN_PAST)
        if not self._deals.publish_reviewed(deal.id, now):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_IN_REVIEW)
        self._db.commit()
        self._log(actor, ActivityAction.DEAL_PUBLISHED, deal.id)
        self._notifications.notify_deal_published(deal.created_by, actor, deal.id, deal.name)
        return DealRead.from_deal(get_deal(self._deals, deal.id), actor)

    def _get_in_review(self, deal_id: UUID, actor: User) -> Deal:
        deal = get_deal(self._deals, deal_id)
        self._ensure_reviewer(deal, actor)
        if deal.status != DealStatus.IN_REVIEW:
            raise ConflictError(DealMessages.NOT_IN_REVIEW)
        return deal

    def _is_awaiting_business(self, deal: Deal) -> bool:
        return (
            deal.business_id is None
            and deal.participating_business_id is None
            and self._offers.exists_for_subject(OfferKind.DEAL_PARTICIPATION, deal.id)
        )

    def _ensure_reviewer(self, deal: Deal, actor: User) -> None:
        is_promoter = any(role.slug == RoleSlug.PROMOTER for role in actor.approved_roles)
        if is_promoter and self._invitations.accepted_user_id(deal.id) == actor.id:
            return
        if self._access.can_view(deal, actor):
            raise AuthorizationError(DealMessages.NOT_REVIEWER)
        raise NotFoundError(DealMessages.NOT_FOUND)

    @staticmethod
    def _with_route(options: list[str], enabled: bool) -> list[str]:
        if enabled:
            return [*options, DeliveryOption.ROUTE.value]
        remaining = [option for option in options if option != DeliveryOption.ROUTE.value]
        if not remaining:
            raise BusinessRuleError(DealMessages.ROUTE_IS_ONLY_OPTION)
        return remaining

    def _log(
        self,
        actor: User,
        action: str,
        deal_id: UUID,
        metadata: dict[str, list[str]] | None = None,
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=deal_id,
            metadata=metadata,
        )
