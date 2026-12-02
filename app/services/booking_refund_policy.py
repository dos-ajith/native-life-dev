from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.plugins.booking import CancellationTier
from app.services.finance_settings_service import percent_of

ZERO = Decimal(0)
MONEY_STEP = Decimal("0.01")
FULL_CHARGE_PERCENT = Decimal(100)
MIN_DAYS_KEY = "min_days_before"
CHARGE_PERCENT_KEY = "charge_percent"


@dataclass(frozen=True)
class PaidAmounts:
    subtotal: Decimal
    tax_percent: Decimal
    total: Decimal


@dataclass(frozen=True)
class RefundQuote:
    days_before_start: int | None
    charge_percent: Decimal
    charge_amount: Decimal
    charge_tax_amount: Decimal
    refund_amount: Decimal

    @property
    def kept_amount(self) -> Decimal:
        return self.charge_amount + self.charge_tax_amount


def policy_snapshot(tiers: Iterable[CancellationTier]) -> list[dict[str, Any]]:
    ordered = sorted(tiers, key=lambda tier: tier.min_days_before, reverse=True)
    return [
        {MIN_DAYS_KEY: tier.min_days_before, CHARGE_PERCENT_KEY: str(tier.charge_percent)}
        for tier in ordered
    ]


def policy_tiers(snapshot: Iterable[Mapping[str, Any]]) -> list[CancellationTier]:
    tiers = [
        CancellationTier(int(item[MIN_DAYS_KEY]), Decimal(str(item[CHARGE_PERCENT_KEY])))
        for item in snapshot
    ]
    return sorted(tiers, key=lambda tier: tier.min_days_before, reverse=True)


def days_before_start(start_date: date, today: date) -> int:
    return (start_date - today).days


def charge_percent_for(tiers: Iterable[CancellationTier], days_before: int) -> Decimal:
    matching = [tier for tier in tiers if tier.min_days_before <= days_before]
    if not matching:
        return FULL_CHARGE_PERCENT
    return max(matching, key=lambda tier: tier.min_days_before).charge_percent


def customer_quote(
    snapshot: Iterable[Mapping[str, Any]], paid: PaidAmounts, days_before: int
) -> RefundQuote:
    charge_percent = charge_percent_for(policy_tiers(snapshot), days_before)
    charge_amount = percent_of(paid.subtotal, charge_percent)
    charge_tax_amount = percent_of(charge_amount, paid.tax_percent)
    refund_amount = max(paid.total - charge_amount - charge_tax_amount, ZERO)
    return RefundQuote(days_before, charge_percent, charge_amount, charge_tax_amount, refund_amount)


def full_refund_quote(paid: PaidAmounts, days_before: int | None) -> RefundQuote:
    return RefundQuote(days_before, ZERO, ZERO, ZERO, paid.total)


def split_kept_amount(kept_total: Decimal, tax_percent: Decimal) -> tuple[Decimal, Decimal]:
    base = kept_total * FULL_CHARGE_PERCENT / (FULL_CHARGE_PERCENT + tax_percent)
    charge_amount = base.quantize(MONEY_STEP, ROUND_HALF_UP)
    return charge_amount, kept_total - charge_amount
