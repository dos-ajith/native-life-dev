from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError
from app.core.messages import DealMessages
from app.models.deal import Deal, DealDeliveredBy, DealPurchaseMode, DealStatus
from app.models.notification import NotificationType
from app.models.offer import OfferKind
from app.models.user import User
from app.plugins.registry import PluginRegistry
from app.realtime.publisher import RealtimePublisher
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.deal_repository import DealRepository
from app.schemas.deal import DealRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import DealAccessPolicy, ensure_draft, get_deal
from app.services.deal_eligibility_service import DealEligibilityService
from app.services.deal_expiry_service import deal_clock_now
from app.services.deal_participation_search import DealParticipationSearch
from app.services.deal_product_item_service import DealProductItemService
from app.services.deal_publication_search import DealPublicationSearch
from app.services.deal_service import DealContentValidator, promoted_hub
from app.services.notification_service import NotificationService
from app.services.seller_history_service import SellerHistory, SellerHistoryService

PUBLISHED_ON_SUBMIT = frozenset({DealDeliveredBy.DEAL_CREATOR, DealDeliveredBy.DELIVERY_PARTNER})

ENTITY_TYPE = "deal"
DEAL_MAX_ACCEPTANCES = 1


@dataclass(frozen=True)
class SearchPick:
    kind: OfferKind
    candidate_id: UUID


def _picked_for(kind: OfferKind, pick: SearchPick | None) -> UUID | None:
    return pick.candidate_id if pick is not None and pick.kind == kind else None


@dataclass(frozen=True)
class DealSubmissionResult:
    deal: DealRead
    invited_count: int
    message: str


def _ensure_sets_priced(deal: Deal) -> None:
    if deal.purchase_mode != DealPurchaseMode.ALL_TOGETHER:
        return
    for item in deal.items:
        if item.deal_price is None:
            raise BusinessRuleError(DealMessages.ALL_TOGETHER_NEEDS_PRICE.format(name=item.name))


class DealSubmissionService:
    def __init__(
        self,
        db: Session,
        publisher: RealtimePublisher | None = None,
        registry: PluginRegistry | None = None,
    ) -> None:
        self._db = db
        self._product_items = DealProductItemService(db, registry)
        self._deals = DealRepository(db)
        self._invitations = DealInvitationRepository(db)
        self._content = DealContentValidator(db)
        self._access = DealAccessPolicy(db)
        self._search = DealPublicationSearch(db, publisher)
        self._participation = DealParticipationSearch(db, publisher)
        self._eligibility = DealEligibilityService(db)
        self._history = SellerHistoryService(db)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def submit(self, deal_id: UUID, actor: User) -> DealSubmissionResult:
        deal = get_deal(self._deals, deal_id)
        self._access.ensure_owner(deal, actor)
        return self._submit(deal, actor, None)

    def resubmit_for_creator(
        self, deal_id: UUID, admin: User, pick: SearchPick | None
    ) -> DealSubmissionResult:
        return self._submit(get_deal(self._deals, deal_id), admin, pick)

    def _submit(self, deal: Deal, actor: User, pick: SearchPick | None) -> DealSubmissionResult:
        creator = deal.creator
        ensure_draft(deal)
        village_id = self._ensure_ready(deal, creator)
        now = deal_clock_now()
        history = self._history.check(deal, now)
        if not self._deals.mark_submitted(deal.id, now, None, DEAL_MAX_ACCEPTANCES):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_DRAFT)
        self._deals.set_primary_village(deal.id, village_id)
        if deal.delivered_by in PUBLISHED_ON_SUBMIT:
            if history is SellerHistory.NEGATIVE:
                return self._hold_for_review(deal, actor, village_id)
            return self._publish_without_partners(deal, actor, village_id, now, history)
        own_role_id = self._eligibility.verified_promoter_role_id(creator)
        if own_role_id is not None and deal.business_id is not None:
            return self._publish_by_creator(deal, actor, own_role_id, village_id, now, history)
        if own_role_id is not None:
            self._invitations.add_accepted(deal.id, creator.id, own_role_id, now)
        self._db.commit()
        metadata: dict[str, object] = {
            "village_id": str(village_id),
            "seller_history": history.value,
        }
        self._log(actor, ActivityAction.DEAL_SUBMITTED, deal.id, metadata)
        self._tell_creator(deal, actor)
        if deal.business_id is not None:
            return self._ask_promoter(deal, actor, pick)
        if own_role_id is not None:
            return self._ask_business(deal, actor, pick)
        return self._ask_both(deal, actor, pick)

    def _tell_creator(self, deal: Deal, actor: User) -> None:
        if actor.id != deal.created_by:
            self._notifications.notify_deal_event(
                deal.created_by,
                actor,
                NotificationType.DEAL_RESUBMITTED_BY_ADMIN,
                deal.id,
                deal.name,
            )

    def _ask_promoter(
        self, deal: Deal, actor: User, pick: SearchPick | None
    ) -> DealSubmissionResult:
        picked_id = _picked_for(OfferKind.DEAL_PUBLICATION, pick)
        if self._search.start(deal, actor, picked_id) is None:
            return self._result(deal.id, actor, 0, DealMessages.NO_PROMOTER_NEARBY)
        return self._result(deal.id, actor, 1, DealMessages.SUBMITTED)

    def _ask_business(
        self, deal: Deal, actor: User, pick: SearchPick | None
    ) -> DealSubmissionResult:
        picked_id = _picked_for(OfferKind.DEAL_PARTICIPATION, pick)
        if self._participation.start(deal, actor, picked_id) is None:
            return self._result(deal.id, actor, 0, DealMessages.NO_BUSINESS_NEARBY)
        return self._result(deal.id, actor, 0, DealMessages.SUBMITTED_AWAITING_BUSINESS)

    def _ask_both(self, deal: Deal, actor: User, pick: SearchPick | None) -> DealSubmissionResult:
        picked_id = _picked_for(OfferKind.DEAL_PARTICIPATION, pick)
        if (
            self._search.ranked_candidates(deal.id)
            and self._participation.start(deal, actor, picked_id) is None
        ):
            return self._result(deal.id, actor, 0, DealMessages.NO_BUSINESS_NEARBY)
        return self._ask_promoter(deal, actor, pick)

    def _publish_by_creator(
        self,
        deal: Deal,
        actor: User,
        role_id: UUID,
        village_id: UUID,
        now: datetime,
        history: SellerHistory,
    ) -> DealSubmissionResult:
        if self._deals.record_acceptance(deal.id, now) is None:
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_PENDING)
        self._invitations.add_accepted(deal.id, deal.created_by, role_id, now)
        self._db.commit()
        metadata: dict[str, object] = {
            "invited_count": 0,
            "village_id": str(village_id),
            "seller_history": history.value,
        }
        self._log(actor, ActivityAction.DEAL_SUBMITTED, deal.id, metadata)
        self._log(actor, ActivityAction.DEAL_ACCEPTED, deal.id, {"self_accepted": True})
        self._log(actor, ActivityAction.DEAL_PUBLISHED, deal.id, {"self_accepted": True})
        self._tell_creator(deal, actor)
        self._notify_business_owner(deal)
        return self._result(deal.id, actor, 0, DealMessages.SUBMITTED)

    def _hold_for_review(self, deal: Deal, actor: User, village_id: UUID) -> DealSubmissionResult:
        if not self._deals.transition(
            deal.id, DealStatus.PENDING_ACCEPTANCE, DealStatus.HELD_FOR_REVIEW
        ):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_PENDING)
        self._db.commit()
        metadata: dict[str, object] = {
            "invited_count": 0,
            "village_id": str(village_id),
            "seller_history": SellerHistory.NEGATIVE.value,
            "delivered_by": deal.delivered_by,
        }
        self._log(actor, ActivityAction.DEAL_SUBMITTED, deal.id, metadata)
        self._log(actor, ActivityAction.DEAL_HELD_FOR_REVIEW, deal.id, {})
        self._tell_creator(deal, actor)
        self._notifications.notify_held_deal_reviewers(deal.creator, deal.id, deal.name)
        return self._result(deal.id, actor, 0, DealMessages.HELD_FOR_REVIEW)

    def _publish_without_partners(
        self,
        deal: Deal,
        actor: User,
        village_id: UUID,
        now: datetime,
        history: SellerHistory,
    ) -> DealSubmissionResult:
        if self._deals.record_acceptance(deal.id, now) is None:
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_PENDING)
        self._db.commit()
        metadata: dict[str, object] = {
            "invited_count": 0,
            "village_id": str(village_id),
            "seller_history": history.value,
            "delivered_by": deal.delivered_by,
        }
        self._log(actor, ActivityAction.DEAL_SUBMITTED, deal.id, metadata)
        published: dict[str, object] = {"delivered_by": deal.delivered_by}
        self._log(actor, ActivityAction.DEAL_PUBLISHED, deal.id, published)
        self._tell_creator(deal, actor)
        self._notify_business_owner(deal)
        return self._result(deal.id, actor, 0, DealMessages.PUBLISHED)

    def _notify_business_owner(self, deal: Deal) -> None:
        if deal.business is not None and deal.business.owner_id != deal.created_by:
            self._notifications.notify_deal_event(
                deal.business.owner_id,
                deal.creator,
                NotificationType.DEAL_PROMOTED_FOR_BUSINESS,
                deal.id,
                deal.name,
            )

    def _ensure_ready(self, deal: Deal, actor: User) -> UUID:
        business = (
            self._content.ensure_can_promote_business(deal.business_id, actor)
            if deal.business_id is not None
            else None
        )
        self._eligibility.ensure_can_sell(actor, business)
        if deal.pre_booking_enabled:
            self._eligibility.ensure_can_pre_book(actor, deal.deal_type)
        if not deal.items:
            raise BusinessRuleError(DealMessages.ITEMS_REQUIRED)
        _ensure_sets_priced(deal)
        if not any(image.is_thumbnail for image in deal.images):
            raise BusinessRuleError(DealMessages.THUMBNAIL_REQUIRED)
        if deal.valid_until is not None and deal.valid_until <= deal_clock_now():
            raise BusinessRuleError(DealMessages.VALID_UNTIL_IN_PAST)
        self._content.ensure_category(deal.category_id)
        if business is not None:
            if business.location is None:
                raise BusinessRuleError(DealMessages.BUSINESS_LOCATION_REQUIRED)
            self._product_items.ensure_ready(deal)
        self._ensure_pickup_point(deal, actor)
        return self._content.primary_village_id(actor)

    @staticmethod
    def _ensure_pickup_point(deal: Deal, actor: User) -> None:
        hub = promoted_hub(deal.business, actor)
        if hub is not None:
            deal.pickup_point = hub
        elif deal.pickup_point is None and deal.business is not None:
            deal.pickup_point = deal.business.location
        if deal.pickup_point is None:
            raise BusinessRuleError(DealMessages.PICKUP_COORDINATES_REQUIRED)

    def _result(
        self, deal_id: UUID, actor: User, invited_count: int, message: str
    ) -> DealSubmissionResult:
        return DealSubmissionResult(
            deal=DealRead.from_deal(get_deal(self._deals, deal_id), actor),
            invited_count=invited_count,
            message=message,
        )

    def _log(self, actor: User, action: str, deal_id: UUID, metadata: dict[str, object]) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=deal_id,
            metadata=metadata,
        )
