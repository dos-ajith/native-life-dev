from collections.abc import Mapping
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.rating import RatingSubject
from app.repositories.rating_repository import RatingRepository
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService
from app.services.ranking import (
    RankedCandidate,
    RankingCandidate,
    ResponseHistory,
    rank_candidates,
)


class DeliveryPartnerRankingService:
    def __init__(self, db: Session) -> None:
        self._ratings = RatingRepository(db)
        self._settings = DeliveryPartnerSettingsService(db)

    def rank(
        self,
        distances_km: Mapping[UUID, float],
        cancellation_histories: Mapping[UUID, ResponseHistory],
    ) -> list[RankedCandidate]:
        settings = self._settings.current()
        averages = self._ratings.average_scores(
            RatingSubject.DELIVERY_PARTNER, distances_km.keys()
        )
        candidates = [
            RankingCandidate(
                id=partner_id,
                distance_km=distance_km,
                average_rating=averages.get(partner_id),
                history=cancellation_histories.get(partner_id, ResponseHistory()),
            )
            for partner_id, distance_km in distances_km.items()
        ]
        return rank_candidates(candidates, settings.ranking_weights, settings.service_radius_km)
