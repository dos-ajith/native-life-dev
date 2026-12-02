import uuid
from decimal import Decimal
from typing import Any

import pytest
from pydantic import ValidationError

from app.plugins.booking import CancellationTier as SdkTier
from plugins.service.packages.backend.booking_provider import PackagesBookingProvider
from plugins.service.packages.backend.models import (
    CancellationTier,
    Package,
    PackageStatus,
)
from plugins.service.packages.backend.publish_rules import publish_blockers
from plugins.service.packages.backend.schemas.package import CancellationPolicyUpdate
from plugins.service.packages.backend.wizard import completed_steps

PRICING_STEP = 4


def _priced_package(tiers: list[CancellationTier]) -> Package:
    return Package(
        id=uuid.uuid4(),
        business_id=uuid.uuid4(),
        category="resort",
        title="Stay",
        description="Lake stay",
        status=PackageStatus.PUBLISHED,
        direct_value=Decimal("6000"),
        package_price=Decimal("5000"),
        tax_percent=Decimal("5"),
        route_points=[],
        media=[],
        cancellation_tiers=tiers,
    )


def _tier(days: int, charge: str) -> CancellationTier:
    return CancellationTier(min_days_before=days, charge_percent=Decimal(charge))


def test_the_policy_needs_one_to_five_tiers_with_distinct_days() -> None:
    CancellationPolicyUpdate(tiers=[{"min_days_before": 7, "charge_percent": 10}])  # type: ignore[list-item]
    for bad in (
        [],
        [
            {"min_days_before": 3, "charge_percent": 10},
            {"min_days_before": 3, "charge_percent": 50},
        ],
        [{"min_days_before": 0, "charge_percent": 10}],
        [{"min_days_before": 400, "charge_percent": 10}],
        [{"min_days_before": 3, "charge_percent": 101}],
        [{"min_days_before": day, "charge_percent": 0} for day in range(1, 7)],
    ):
        with pytest.raises(ValidationError):
            CancellationPolicyUpdate(tiers=bad)  # type: ignore[arg-type]


def test_pricing_step_is_complete_only_with_a_cancellation_policy() -> None:
    assert PRICING_STEP not in completed_steps(_priced_package([]))
    assert PRICING_STEP in completed_steps(_priced_package([_tier(1, "0")]))


def test_publishing_is_blocked_without_a_cancellation_policy() -> None:
    fields = {blocker["field"] for blocker in publish_blockers(_priced_package([]))}
    assert "cancellation_policy" in fields
    covered = {blocker["field"] for blocker in publish_blockers(_priced_package([_tier(1, "0")]))}
    assert "cancellation_policy" not in covered


class FakePackages:
    def __init__(self, package: Package) -> None:
        self.package = package

    def get(self, business_id: Any, item_id: Any) -> Package:
        return self.package


def test_the_booking_provider_hands_the_tiers_to_core(monkeypatch: pytest.MonkeyPatch) -> None:
    package = _priced_package([_tier(7, "10"), _tier(2, "50")])
    monkeypatch.setattr(
        "plugins.service.packages.backend.booking_provider.PackageRepository",
        lambda db: FakePackages(package),
    )
    item = PackagesBookingProvider().find_bookable(None, package.business_id, package.id)  # type: ignore[arg-type]
    assert item is not None
    assert item.cancellation_tiers == (
        SdkTier(7, Decimal("10")),
        SdkTier(2, Decimal("50")),
    )
