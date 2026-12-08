import json
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.messages import SettingMessages
from app.repositories.setting_repository import SettingRepository

PUBLICATION_MAX_DISTANCE_KM_SETTING_KEY = "publication_max_distance_km"
PUBLICATION_TIMEOUT_MINUTES_SETTING_KEY = "publication_timeout_minutes"
PROMOTER_RANKING_WEIGHTS_SETTING_KEY = "promoter_ranking_weights"
PUBLICATION_SETTING_KEYS = frozenset(
    {
        PUBLICATION_MAX_DISTANCE_KM_SETTING_KEY,
        PUBLICATION_TIMEOUT_MINUTES_SETTING_KEY,
        PROMOTER_RANKING_WEIGHTS_SETTING_KEY,
    }
)
DEFAULT_PUBLICATION_MAX_DISTANCE_KM = 25
MIN_PUBLICATION_DISTANCE_KM = 1
MAX_PUBLICATION_DISTANCE_KM = 500
DEFAULT_PUBLICATION_TIMEOUT_MINUTES = 30
MIN_PUBLICATION_TIMEOUT_MINUTES = 1
MAX_PUBLICATION_TIMEOUT_MINUTES = 1440
RANKING_WEIGHT_TOTAL = 100


@dataclass(frozen=True)
class RankingWeights:
    distance: int
    rating: int
    cancellations: int


DEFAULT_PROMOTER_RANKING_WEIGHTS = RankingWeights(distance=50, rating=30, cancellations=20)
RANKING_WEIGHT_NAMES = ("distance", "rating", "cancellations")


@dataclass(frozen=True)
class PublicationSettings:
    max_distance_km: int
    timeout_minutes: int
    ranking_weights: RankingWeights


def serialize_ranking_weights(weights: RankingWeights) -> str:
    return json.dumps({name: getattr(weights, name) for name in RANKING_WEIGHT_NAMES})


def parse_whole_number(key: str, raw: str | None, minimum: int, maximum: int) -> int:
    message = SettingMessages.WHOLE_NUMBER_INVALID.format(
        key=key, minimum=minimum, maximum=maximum
    )
    if raw is None or not raw.strip().isdecimal():
        raise BusinessRuleError(message)
    number = int(raw.strip())
    if not minimum <= number <= maximum:
        raise BusinessRuleError(message)
    return number


def parse_max_distance_km(raw: str | None) -> int:
    return parse_whole_number(
        PUBLICATION_MAX_DISTANCE_KM_SETTING_KEY,
        raw,
        MIN_PUBLICATION_DISTANCE_KM,
        MAX_PUBLICATION_DISTANCE_KM,
    )


def parse_publication_timeout_minutes(raw: str | None) -> int:
    return parse_whole_number(
        PUBLICATION_TIMEOUT_MINUTES_SETTING_KEY,
        raw,
        MIN_PUBLICATION_TIMEOUT_MINUTES,
        MAX_PUBLICATION_TIMEOUT_MINUTES,
    )


def parse_ranking_weights(key: str, raw: str | None) -> RankingWeights:
    message = SettingMessages.RANKING_WEIGHTS_INVALID.format(
        key=key, names=", ".join(RANKING_WEIGHT_NAMES), total=RANKING_WEIGHT_TOTAL
    )
    try:
        data = json.loads(raw or "")
    except json.JSONDecodeError as exc:
        raise BusinessRuleError(message) from exc
    if not isinstance(data, dict) or set(data) != set(RANKING_WEIGHT_NAMES):
        raise BusinessRuleError(message)
    if not all(type(weight) is int and weight >= 0 for weight in data.values()):
        raise BusinessRuleError(message)
    if sum(data.values()) != RANKING_WEIGHT_TOTAL:
        raise BusinessRuleError(message)
    return RankingWeights(**data)


class PublicationSettingsService:
    def __init__(self, db: Session) -> None:
        self._settings = SettingRepository(db)

    def current(self) -> PublicationSettings:
        return PublicationSettings(
            max_distance_km=self.max_distance_km(),
            timeout_minutes=self._timeout_minutes(),
            ranking_weights=self.promoter_ranking_weights(),
        )

    def max_distance_km(self) -> int:
        return parse_max_distance_km(
            self._raw(
                PUBLICATION_MAX_DISTANCE_KM_SETTING_KEY, str(DEFAULT_PUBLICATION_MAX_DISTANCE_KM)
            )
        )

    def timeout(self) -> timedelta:
        return timedelta(minutes=self._timeout_minutes())

    def promoter_ranking_weights(self) -> RankingWeights:
        return parse_ranking_weights(
            PROMOTER_RANKING_WEIGHTS_SETTING_KEY,
            self._raw(
                PROMOTER_RANKING_WEIGHTS_SETTING_KEY,
                serialize_ranking_weights(DEFAULT_PROMOTER_RANKING_WEIGHTS),
            ),
        )

    def ensure_valid(self, key: str, value: str | None) -> None:
        if key == PUBLICATION_MAX_DISTANCE_KM_SETTING_KEY:
            parse_max_distance_km(value)
        elif key == PUBLICATION_TIMEOUT_MINUTES_SETTING_KEY:
            parse_publication_timeout_minutes(value)
        elif key == PROMOTER_RANKING_WEIGHTS_SETTING_KEY:
            parse_ranking_weights(key, value)

    def _timeout_minutes(self) -> int:
        return parse_publication_timeout_minutes(
            self._raw(
                PUBLICATION_TIMEOUT_MINUTES_SETTING_KEY, str(DEFAULT_PUBLICATION_TIMEOUT_MINUTES)
            )
        )

    def _raw(self, key: str, default: str) -> str | None:
        setting = self._settings.get_by_key(key)
        return setting.value if setting is not None else default
