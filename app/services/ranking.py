from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from app.models.rating import MAX_SCORE, MIN_SCORE
from app.services.publication_settings_service import RANKING_WEIGHT_TOTAL, RankingWeights

NEUTRAL_RATING_SCORE = 0.5
FULL_SCORE = 1.0
SCORE_DECIMALS = 6


@dataclass(frozen=True)
class ResponseHistory:
    received: int = 0
    missed: int = 0


@dataclass(frozen=True)
class RankingCandidate:
    id: UUID
    distance_km: float
    average_rating: float | None
    history: ResponseHistory


@dataclass(frozen=True)
class RankedCandidate:
    id: UUID
    distance_km: float
    score: float


def distance_score(distance_km: float, max_distance_km: int) -> float:
    return FULL_SCORE - distance_km / max_distance_km


def rating_score(average_rating: float | None) -> float:
    if average_rating is None:
        return NEUTRAL_RATING_SCORE
    return (average_rating - MIN_SCORE) / (MAX_SCORE - MIN_SCORE)


def answered_score(history: ResponseHistory) -> float:
    if history.received == 0:
        return FULL_SCORE
    return FULL_SCORE - history.missed / history.received


def _scored(
    candidate: RankingCandidate, weights: RankingWeights, max_distance_km: int
) -> RankedCandidate:
    weighted = (
        weights.distance * distance_score(candidate.distance_km, max_distance_km)
        + weights.rating * rating_score(candidate.average_rating)
        + weights.cancellations * answered_score(candidate.history)
    )
    return RankedCandidate(
        id=candidate.id,
        distance_km=candidate.distance_km,
        score=round(weighted / RANKING_WEIGHT_TOTAL, SCORE_DECIMALS),
    )


def rank_candidates(
    candidates: Iterable[RankingCandidate], weights: RankingWeights, max_distance_km: int
) -> list[RankedCandidate]:
    in_range = [
        _scored(candidate, weights, max_distance_km)
        for candidate in candidates
        if candidate.distance_km <= max_distance_km
    ]
    return sorted(in_range, key=lambda ranked: (-ranked.score, ranked.distance_km, ranked.id))
