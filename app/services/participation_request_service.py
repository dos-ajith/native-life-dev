from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import DealMessages, ParticipationRequestMessages
from app.core.timezone import naive_app_now
from app.models.business import Business, BusinessStatus, BusinessVerificationStatus
from app.models.deal import DealStatus
from app.models.notification import NotificationType
from app.models.offer import Offer
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.business_repository import BusinessRepository
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.deal_repository import DealRepository
from app.repositories.offer_repository import OfferRepository
from app.schemas.deal import DealRead
from app.schemas.participation_request import ParticipationRequestRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import get_deal
from app.services.deal_expiry_service import deal_clock_now
from app.services.deal_participation_search import KIND, DealParticipationSearch
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferService

ENTITY_TYPE = "deal"


class ParticipationRequestService:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._invitations = DealInvitationRepository(db)
        self._businesses = BusinessRepository(db)
        self._offer_rows = OfferRepository(db)
        self._offers = OfferService(db)
        self._search = DealParticipationSearch(db, publisher)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def list_open(self, actor: User) -> list[ParticipationRequestRead]:
        offers = self._offer_rows.list_pending_for_candidate(KIND, actor.id, naive_app_now())
        reads = (self._read(offer, actor) for offer in offers)
        return [read for read in reads if read is not None]

    def accept(self, deal_id: UUID, actor: User) -> DealRead:
        offer = self._pending_offer(deal_id, actor)
        business = self._active_business(offer)
        self._lock_deal(deal_id)
        self._ensure_not_ended(deal_id)
        self._deals.set_participating_business(deal_id, business.id)
        promoter_id = self._invitations.accepted_user_id(deal_id)
        published = self._publish_promoters_own(deal_id, promoter_id) or self._publish_reviewed(
            deal_id, promoter_id
        )
        self._offers.accept(KIND, deal_id, actor)
        self._log(actor, ActivityAction.DEAL_PARTICIPATION_ACCEPTED, offer)
        deal = get_deal(self._deals, deal_id)
        self._notifications.notify_deal_event(
            deal.created_by,
            actor,
            NotificationType.DEAL_PARTICIPATION_ACCEPTED,
            deal.id,
            deal.name,
        )
        if published:
            self._log(actor, ActivityAction.DEAL_PUBLISHED, offer)
            self._notifications.notify_deal_published(deal.created_by, actor, deal.id, deal.name)
            if promoter_id is not None and promoter_id != deal.created_by:
                self._notifications.notify_deal_event(
                    promoter_id, actor, NotificationType.DEAL_AUTO_PUBLISHED, deal.id, deal.name
                )
        elif promoter_id is not None:
            self._notifications.notify_deal_event(
                promoter_id, actor, NotificationType.DEAL_READY_TO_PUBLISH, deal.id, deal.name
            )
        return DealRead.from_deal(deal, actor)

    def decline(self, deal_id: UUID, actor: User) -> None:
        offer = self._pending_offer(deal_id, actor)
        self._lock_deal(deal_id)
        self._search.decline(deal_id, actor)
        self._log(actor, ActivityAction.DEAL_PARTICIPATION_DECLINED, offer)

    def _pending_offer(self, deal_id: UUID, actor: User) -> Offer:
        offer = self._offer_rows.get_pending(KIND, deal_id)
        if offer is None or offer.candidate_id != actor.id:
            raise NotFoundError(ParticipationRequestMessages.NOT_FOUND)
        return offer

    def _active_business(self, offer: Offer) -> Business:
        business = (
            self._businesses.get_by_id(offer.business_id) if offer.business_id is not None else None
        )
        if (
            business is None
            or business.status != BusinessStatus.ACTIVE
            or business.verification_status != BusinessVerificationStatus.VERIFIED
        ):
            raise ConflictError(ParticipationRequestMessages.BUSINESS_NOT_ACTIVE)
        return business

    def _ensure_not_ended(self, deal_id: UUID) -> None:
        deal = get_deal(self._deals, deal_id)
        if deal.valid_until is not None and deal.valid_until <= deal_clock_now():
            self._db.rollback()
            raise BusinessRuleError(ParticipationRequestMessages.DEAL_ENDED)

    def _publish_promoters_own(self, deal_id: UUID, promoter_id: UUID | None) -> bool:
        if promoter_id is None or promoter_id != get_deal(self._deals, deal_id).created_by:
            return False
        return self._deals.record_acceptance(deal_id, deal_clock_now()) == DealStatus.PUBLISHED

    def _publish_reviewed(self, deal_id: UUID, promoter_id: UUID | None) -> bool:
        return promoter_id is not None and self._deals.publish_reviewed(deal_id, deal_clock_now())

    def _lock_deal(self, deal_id: UUID) -> None:
        if not self._deals.lock_awaiting_business(deal_id):
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_PENDING)

    def _read(self, offer: Offer, viewer: User) -> ParticipationRequestRead | None:
        deal = self._deals.get_by_id(offer.subject_id)
        business = (
            self._businesses.get_by_id(offer.business_id) if offer.business_id is not None else None
        )
        if deal is None or business is None:
            return None
        return ParticipationRequestRead.from_offer(offer, business, deal, viewer)

    def _log(self, actor: User, action: str, offer: Offer) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=offer.subject_id,
            metadata={"business_id": str(offer.business_id)},
        )
