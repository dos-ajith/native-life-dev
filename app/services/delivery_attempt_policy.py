from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.messages import DeliveryRequestMessages
from app.models.delivery_attempt import DeliveryFailureReason
from app.repositories.setting_repository import SettingRepository

DELIVERY_MAX_ATTEMPTS_SETTING_KEY = "delivery_max_attempts"
DEFAULT_DELIVERY_MAX_ATTEMPTS = 2
MIN_DELIVERY_MAX_ATTEMPTS = 1
MAX_DELIVERY_MAX_ATTEMPTS = 5
FINAL_FAILURE_REASONS = frozenset({DeliveryFailureReason.CUSTOMER_REFUSED})


def parse_max_attempts(raw: str | None) -> int:
    message = DeliveryRequestMessages.MAX_ATTEMPTS_INVALID.format(
        key=DELIVERY_MAX_ATTEMPTS_SETTING_KEY,
        minimum=MIN_DELIVERY_MAX_ATTEMPTS,
        maximum=MAX_DELIVERY_MAX_ATTEMPTS,
    )
    if raw is None or not raw.strip().isdigit():
        raise BusinessRuleError(message)
    attempts = int(raw.strip())
    if not MIN_DELIVERY_MAX_ATTEMPTS <= attempts <= MAX_DELIVERY_MAX_ATTEMPTS:
        raise BusinessRuleError(message)
    return attempts


def is_final_attempt(reason: DeliveryFailureReason, attempt_count: int, max_attempts: int) -> bool:
    return reason in FINAL_FAILURE_REASONS or attempt_count >= max_attempts


class DeliveryAttemptPolicy:
    def __init__(self, db: Session) -> None:
        self._settings = SettingRepository(db)

    def max_attempts(self) -> int:
        setting = self._settings.get_by_key(DELIVERY_MAX_ATTEMPTS_SETTING_KEY)
        if setting is None:
            return DEFAULT_DELIVERY_MAX_ATTEMPTS
        return parse_max_attempts(setting.value)

    def ensure_valid(self, value: str | None) -> None:
        parse_max_attempts(value)
