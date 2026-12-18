from datetime import datetime

from app.core.exceptions import BusinessRuleError, ConflictError
from app.core.messages import DealMessages
from app.models.deal import Deal, DealStatus
from app.services.deal_expiry_service import deal_clock_now


def has_started(deal: Deal, now: datetime) -> bool:
    return deal.starts_at is None or deal.starts_at <= now


def earliest_delivery(deal: Deal | None, now: datetime) -> datetime:
    if deal is None or deal.starts_at is None:
        return now
    return max(now, deal.starts_at)


def ensure_deal_open(deal: Deal) -> None:
    if deal.status == DealStatus.CLOSED:
        raise ConflictError(DealMessages.DEAL_CLOSED)
    if deal.status == DealStatus.ON_HOLD:
        raise ConflictError(DealMessages.ON_HOLD)
    if deal.status != DealStatus.PUBLISHED:
        raise ConflictError(DealMessages.NOT_PUBLISHED)
    now = deal_clock_now()
    if not deal.pre_booking_enabled and not has_started(deal, now):
        raise BusinessRuleError(DealMessages.NOT_STARTED)
    if deal.valid_until is not None and deal.valid_until <= now:
        raise BusinessRuleError(DealMessages.ENDED)
