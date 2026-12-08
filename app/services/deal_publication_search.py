from datetime import timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.models.deal import Deal
from app.models.offer import Offer, OfferKind
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.deal_repository import DealRepository
from app.repositories.promoter_location_repository import PromoterLocationRepository
from app.services.activity_log_service import ActivityLogService
from app.services.escalation_service import EscalationService
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferService
from app.services.promoter_ranking_service import PromoterRankingService
from app.services.publication_settings_service import PublicationSettingsService

KIND = OfferKind.DEAL_PUBLICATION
ENTITY_TYPE = "deal"


class DealPublicationSearch:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._locations = PromoterLocationRepository(db)
        self._offers = OfferService(db)
        self._ranking = PromoterRankingService(db)
        self._settings = PublicationSettingsService(db)
        self._escalations = EscalationService(db)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def ranked_candidate_ids(self, subject_id: UUID) -> list[UUID]:
        distances = self._locations.distances_to_deal_km(
            subject_id, self._settings.max_distance_km()
        )
        histories = self._offers.response_histories(KIND, distances.keys())
        return [candidate.id for candidate in self._ranking.rank(distances, histories)]

    def window(self) -> timedelta:
        return self._settings.timeout()

    def start(self, deal: Deal, actor: User) -> Offer | None:
        offer = self._offers.start(
            KIND, deal.id, self.ranked_candidate_ids(deal.id), self.window(), actor
        )
        self._follow_up(deal.id, offer, actor)
        return offer

    def decline(self, deal_id: UUID, actor: User) -> None:
        following = self._offers.reject(
            KIND, deal_id, self.ranked_candidate_ids(deal_id), self.window(), actor
        )
        self._follow_up(deal_id, following, None)

    def offered(self, offer: Offer) -> None:
        deal = self._deals.get_by_id(offer.subject_id)
        if deal is not None:
            self._notifications.notify_deal_acceptance_requested(
                offer.candidate_id, deal.creator, deal.id, deal.name
            )

    def exhausted(self, subject_id: UUID) -> None:
        self._return_to_draft(subject_id, None)

    def _follow_up(self, deal_id: UUID, offer: Offer | None, actor: User | None) -> None:
        if offer is None:
            self._return_to_draft(deal_id, actor)
        else:
            self.offered(offer)

    def _return_to_draft(self, deal_id: UUID, actor: User | None) -> None:
        if not self._deals.return_to_draft(deal_id):
            self._db.rollback()
            return
        self._db.commit()
        deal = self._deals.get_by_id(deal_id)
        if deal is None:
            return
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DEAL_RETURNED_TO_DRAFT,
            entity_type=ENTITY_TYPE,
            entity_id=deal.id,
        )
        self._notifications.notify_deal_returned_to_draft(deal.created_by, deal.id, deal.name)
        village_id = self._deals.primary_village_id(deal.id)
        if village_id is not None:
            self._escalations.raise_for_deal_publication(deal.id, deal.name, village_id, actor)
