from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from app.repositories.setting_repository import SettingRepository
from app.services.finance_settings_service import parse_percent
from app.services.publication_settings_service import (
    RankingWeights,
    parse_ranking_weights,
    parse_whole_number,
    serialize_ranking_weights,
)

PARTICIPATION_TIMEOUT_MINUTES_SETTING_KEY = "participation_timeout_minutes"
PARTICIPATION_COMMISSION_PERCENT_SETTING_KEY = "participation_commission_percent"
BUSINESS_RANKING_WEIGHTS_SETTING_KEY = "business_ranking_weights"
MIN_PARTICIPATION_TIMEOUT_MINUTES = 1
MAX_PARTICIPATION_TIMEOUT_MINUTES = 1440

DEFAULT_PARTICIPATION_SETTINGS = {
    PARTICIPATION_TIMEOUT_MINUTES_SETTING_KEY: "30",
    PARTICIPATION_COMMISSION_PERCENT_SETTING_KEY: "0",
    BUSINESS_RANKING_WEIGHTS_SETTING_KEY: serialize_ranking_weights(
        RankingWeights(distance=50, rating=30, cancellations=20)
    ),
}


@dataclass(frozen=True)
class ParticipationSettings:
    timeout_minutes: int
    commission_percent: Decimal
    ranking_weights: RankingWeights


def parse_participation_timeout_minutes(raw: str | None) -> int:
    return parse_whole_number(
        PARTICIPATION_TIMEOUT_MINUTES_SETTING_KEY,
        raw,
        MIN_PARTICIPATION_TIMEOUT_MINUTES,
        MAX_PARTICIPATION_TIMEOUT_MINUTES,
    )


def parse_participation_commission_percent(raw: str | None) -> Decimal:
    return parse_percent(PARTICIPATION_COMMISSION_PERCENT_SETTING_KEY, raw)


class ParticipationSettingsService:
    def __init__(self, db: Session) -> None:
        self._settings = SettingRepository(db)

    def current(self) -> ParticipationSettings:
        return ParticipationSettings(
            timeout_minutes=parse_participation_timeout_minutes(
                self._raw(PARTICIPATION_TIMEOUT_MINUTES_SETTING_KEY)
            ),
            commission_percent=parse_participation_commission_percent(
                self._raw(PARTICIPATION_COMMISSION_PERCENT_SETTING_KEY)
            ),
            ranking_weights=parse_ranking_weights(
                BUSINESS_RANKING_WEIGHTS_SETTING_KEY,
                self._raw(BUSINESS_RANKING_WEIGHTS_SETTING_KEY),
            ),
        )

    def ensure_valid(self, key: str, value: str | None) -> None:
        if key == PARTICIPATION_TIMEOUT_MINUTES_SETTING_KEY:
            parse_participation_timeout_minutes(value)
        elif key == PARTICIPATION_COMMISSION_PERCENT_SETTING_KEY:
            parse_participation_commission_percent(value)
        elif key == BUSINESS_RANKING_WEIGHTS_SETTING_KEY:
            parse_ranking_weights(key, value)

    def _raw(self, key: str) -> str | None:
        setting = self._settings.get_by_key(key)
        return setting.value if setting is not None else DEFAULT_PARTICIPATION_SETTINGS[key]
