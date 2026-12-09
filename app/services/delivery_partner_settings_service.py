from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.messages import SettingMessages
from app.repositories.setting_repository import SettingRepository
from app.services.publication_settings_service import (
    DEFAULT_PROMOTER_RANKING_WEIGHTS,
    RankingWeights,
    parse_ranking_weights,
    parse_whole_number,
    serialize_ranking_weights,
)

PARTNER_SERVICE_RADIUS_KM_SETTING_KEY = "partner_service_radius_km"
PARTNER_OFFER_TIMEOUT_MINUTES_SETTING_KEY = "partner_offer_timeout_minutes"
PARTNER_AUTO_OFFLINE_MINUTES_SETTING_KEY = "partner_auto_offline_minutes"
PARTNER_RUN_OFFER_LEAD_MINUTES_SETTING_KEY = "partner_run_offer_lead_minutes"
PARTNER_RATE_PER_KM_SETTING_KEY = "partner_rate_per_km"
PARTNER_CASH_LIMIT_SETTING_KEY = "partner_cash_in_hand_limit"
PARTNER_RANKING_WEIGHTS_SETTING_KEY = "partner_ranking_weights"

WHOLE_NUMBER_BOUNDS = {
    PARTNER_SERVICE_RADIUS_KM_SETTING_KEY: (1, 500),
    PARTNER_OFFER_TIMEOUT_MINUTES_SETTING_KEY: (1, 1440),
    PARTNER_AUTO_OFFLINE_MINUTES_SETTING_KEY: (1, 1440),
    PARTNER_RUN_OFFER_LEAD_MINUTES_SETTING_KEY: (1, 1440),
}
MAX_AMOUNTS = {
    PARTNER_RATE_PER_KM_SETTING_KEY: Decimal(1000),
    PARTNER_CASH_LIMIT_SETTING_KEY: Decimal(1_000_000),
}
AMOUNT_STEP = Decimal("0.01")

DEFAULT_PARTNER_SETTINGS = {
    PARTNER_SERVICE_RADIUS_KM_SETTING_KEY: "10",
    PARTNER_OFFER_TIMEOUT_MINUTES_SETTING_KEY: "2",
    PARTNER_AUTO_OFFLINE_MINUTES_SETTING_KEY: "5",
    PARTNER_RUN_OFFER_LEAD_MINUTES_SETTING_KEY: "60",
    PARTNER_RATE_PER_KM_SETTING_KEY: "0",
    PARTNER_CASH_LIMIT_SETTING_KEY: "0",
    PARTNER_RANKING_WEIGHTS_SETTING_KEY: serialize_ranking_weights(
        DEFAULT_PROMOTER_RANKING_WEIGHTS
    ),
}


@dataclass(frozen=True)
class DeliveryPartnerSettings:
    service_radius_km: int
    offer_timeout_minutes: int
    auto_offline_minutes: int
    run_offer_lead_minutes: int
    rate_per_km: Decimal
    cash_in_hand_limit: Decimal
    ranking_weights: RankingWeights

    def oldest_online_location(self, now: datetime) -> datetime:
        return now - timedelta(minutes=self.auto_offline_minutes)


def parse_amount(key: str, raw: str | None) -> Decimal:
    maximum = MAX_AMOUNTS[key]
    message = SettingMessages.AMOUNT_INVALID.format(key=key, maximum=maximum)
    try:
        amount = Decimal((raw or "").strip())
    except InvalidOperation as exc:
        raise BusinessRuleError(message) from exc
    if not amount.is_finite() or not 0 <= amount <= maximum:
        raise BusinessRuleError(message)
    if amount != amount.quantize(AMOUNT_STEP):
        raise BusinessRuleError(message)
    return amount.quantize(AMOUNT_STEP)


class DeliveryPartnerSettingsService:
    def __init__(self, db: Session) -> None:
        self._settings = SettingRepository(db)

    def current(self) -> DeliveryPartnerSettings:
        return DeliveryPartnerSettings(
            service_radius_km=self._whole_number(PARTNER_SERVICE_RADIUS_KM_SETTING_KEY),
            offer_timeout_minutes=self._whole_number(PARTNER_OFFER_TIMEOUT_MINUTES_SETTING_KEY),
            auto_offline_minutes=self._whole_number(PARTNER_AUTO_OFFLINE_MINUTES_SETTING_KEY),
            run_offer_lead_minutes=self._whole_number(
                PARTNER_RUN_OFFER_LEAD_MINUTES_SETTING_KEY
            ),
            rate_per_km=self._amount(PARTNER_RATE_PER_KM_SETTING_KEY),
            cash_in_hand_limit=self._amount(PARTNER_CASH_LIMIT_SETTING_KEY),
            ranking_weights=parse_ranking_weights(
                PARTNER_RANKING_WEIGHTS_SETTING_KEY,
                self._raw(PARTNER_RANKING_WEIGHTS_SETTING_KEY),
            ),
        )

    def ensure_valid(self, key: str, value: str | None) -> None:
        if key in WHOLE_NUMBER_BOUNDS:
            parse_whole_number(key, value, *WHOLE_NUMBER_BOUNDS[key])
        elif key in MAX_AMOUNTS:
            parse_amount(key, value)
        elif key == PARTNER_RANKING_WEIGHTS_SETTING_KEY:
            parse_ranking_weights(key, value)

    def _whole_number(self, key: str) -> int:
        return parse_whole_number(key, self._raw(key), *WHOLE_NUMBER_BOUNDS[key])

    def _amount(self, key: str) -> Decimal:
        return parse_amount(key, self._raw(key))

    def _raw(self, key: str) -> str | None:
        setting = self._settings.get_by_key(key)
        return setting.value if setting is not None else DEFAULT_PARTNER_SETTINGS[key]
