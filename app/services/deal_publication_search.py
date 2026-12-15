from datetime import timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.deal import Deal
from app.models.offer import Offer, OfferKind
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.deal_repository import DealRepository
from app.repositories.promoter_location_repository import PromoterLocationRepository
from app.services.deal_draft_return import DealDraftReturn
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferCandidate, OfferService, picked_first
from app.services.promoter_ranking_service import PromoterRankingService
from app.services.publication_settings_service import PublicationSettingsService

KIND = OfferKind.DEAL_PUBLICATION


class DealPublicationSearch:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._deals = DealRepository(db)
        self._locations = PromoterLocationRepository(db)
        self._offers = OfferService(db)
        self._ranking = PromoterRankingService(db)
        self._settings = PublicationSettingsService(db)
        self._draft_return = DealDraftReturn(db, publisher)
        self._notifications = NotificationService(db, publisher)

    def ranked_candidates(self, subject_id: UUID) -> list[OfferCandidate]:
        distances = self._locations.distances_to_deal_km(
            subject_id, self._settings.max_distance_km()
        )
        histories = self._offers.response_histories(KIND, distances.keys())
        ranked = self._ranking.rank(distances, histories)
        return [
            OfferCandidate(candidate.id, distance_km=candidate.distance_km) for candidate in ranked
        ]

    def window(self) -> timedelta:
        return self._settings.timeout()

    def start(self, deal: Deal, actor: User, picked_id: UUID | None = None) -> Offer | None:
        candidates = picked_first(self.ranked_candidates(deal.id), picked_id)
        offer = self._offers.start(KIND, deal.id, candidates, self.window(), actor)
        self._follow_up(deal.id, offer, actor)
        return offer

    def decline(self, deal_id: UUID, actor: User) -> None:
        following = self._offers.reject(
            KIND, deal_id, self.ranked_candidates(deal_id), self.window(), actor
        )
        self._follow_up(deal_id, following, None)

    def offered(self, offer: Offer) -> None:
        deal = self._deals.get_by_id(offer.subject_id)
        if deal is not None:
            self._notifications.notify_deal_acceptance_requested(
                offer.candidate_id, deal.creator, deal.id, deal.name
            )

    def exhausted(self, subject_id: UUID) -> None:
        self._draft_return.after_failed(KIND, subject_id, None)

    def _follow_up(self, deal_id: UUID, offer: Offer | None, actor: User | None) -> None:
        if offer is None:
            self._draft_return.after_failed(KIND, deal_id, actor)
        else:
            self.offered(offer)
