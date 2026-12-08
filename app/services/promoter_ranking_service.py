from collections.abc import Mapping
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.rating import RatingSubject
from app.repositories.rating_repository import RatingRepository
from app.services.publication_settings_service import PublicationSettingsService
from app.services.ranking import (
    RankedCandidate,
    RankingCandidate,
    ResponseHistory,
    rank_candidates,
)


class PromoterRankingService:
    def __init__(self, db: Session) -> None:
        self._ratings = RatingRepository(db)
        self._settings = PublicationSettingsService(db)

    def rank(
        self,
        distances_km: Mapping[UUID, float],
        histories: Mapping[UUID, ResponseHistory],
    ) -> list[RankedCandidate]:
        averages = self._ratings.average_scores(RatingSubject.PROMOTER, distances_km.keys())
        candidates = [
            RankingCandidate(
                id=promoter_id,
                distance_km=distance_km,
                average_rating=averages.get(promoter_id),
                history=histories.get(promoter_id, ResponseHistory()),
            )
            for promoter_id, distance_km in distances_km.items()
        ]
        return rank_candidates(
            candidates,
            self._settings.promoter_ranking_weights(),
            self._settings.max_distance_km(),
        )
