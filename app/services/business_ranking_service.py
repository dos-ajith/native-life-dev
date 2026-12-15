from collections.abc import Collection, Mapping
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.rating import RatingSubject
from app.repositories.business_repository import NearbyBusiness
from app.repositories.rating_repository import RatingRepository
from app.services.participation_settings_service import ParticipationSettingsService
from app.services.ranking import RankingCandidate, ResponseHistory, rank_candidates


class BusinessRankingService:
    def __init__(self, db: Session) -> None:
        self._ratings = RatingRepository(db)
        self._settings = ParticipationSettingsService(db)

    def rank(
        self,
        businesses: Collection[NearbyBusiness],
        owner_histories: Mapping[UUID, ResponseHistory],
        max_distance_km: int,
    ) -> list[NearbyBusiness]:
        by_id = {business.id: business for business in businesses}
        averages = self._ratings.average_scores(RatingSubject.BUSINESS, by_id.keys())
        candidates = [
            RankingCandidate(
                id=business.id,
                distance_km=business.distance_km,
                average_rating=averages.get(business.id),
                history=owner_histories.get(business.owner_id, ResponseHistory()),
            )
            for business in businesses
        ]
        ranked = rank_candidates(
            candidates, self._settings.current().ranking_weights, max_distance_km
        )
        return [by_id[candidate.id] for candidate in ranked]
