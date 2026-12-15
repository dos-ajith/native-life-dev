from datetime import timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.business_categories import BusinessCategorySlug
from app.models.deal import Deal
from app.models.notification import NotificationType
from app.models.offer import Offer, OfferKind
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.business_repository import BusinessRepository
from app.repositories.category_repository import CategoryRepository
from app.repositories.deal_repository import DealRepository
from app.services.business_ranking_service import BusinessRankingService
from app.services.deal_draft_return import DealDraftReturn
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferCandidate, OfferService, picked_first
from app.services.participation_settings_service import ParticipationSettingsService
from app.services.publication_settings_service import PublicationSettingsService

KIND = OfferKind.DEAL_PARTICIPATION


class DealParticipationSearch:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._deals = DealRepository(db)
        self._businesses = BusinessRepository(db)
        self._categories = CategoryRepository(db)
        self._offers = OfferService(db)
        self._ranking = BusinessRankingService(db)
        self._settings = ParticipationSettingsService(db)
        self._publication_settings = PublicationSettingsService(db)
        self._draft_return = DealDraftReturn(db, publisher)
        self._notifications = NotificationService(db, publisher)

    def ranked_candidates(self, subject_id: UUID) -> list[OfferCandidate]:
        product_root = self._categories.get_by_slug(BusinessCategorySlug.PRODUCT)
        if product_root is None:
            return []
        max_distance_km = self._publication_settings.max_distance_km()
        businesses = self._businesses.list_participation_candidates(
            subject_id, product_root.id, max_distance_km
        )
        histories = self._offers.response_histories(
            KIND, {business.owner_id for business in businesses}
        )
        return [
            OfferCandidate(
                user_id=business.owner_id,
                business_id=business.id,
                distance_km=business.distance_km,
            )
            for business in self._ranking.rank(businesses, histories, max_distance_km)
        ]

    def window(self) -> timedelta:
        return timedelta(minutes=self._settings.current().timeout_minutes)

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
            self._notifications.notify_deal_event(
                offer.candidate_id,
                deal.creator,
                NotificationType.DEAL_PARTICIPATION_REQUESTED,
                deal.id,
                deal.name,
            )

    def exhausted(self, subject_id: UUID) -> None:
        self._draft_return.after_failed(KIND, subject_id, None)

    def _follow_up(self, deal_id: UUID, offer: Offer | None, actor: User | None) -> None:
        if offer is None:
            self._draft_return.after_failed(KIND, deal_id, actor)
        else:
            self.offered(offer)
