import uuid
from datetime import datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest

from app.plugins import orders, sdk
from app.plugins.orders import OrderSummary, find_order_summaries

PLACED_AT = datetime(2026, 11, 16, 9, 0)


class FakeRepository:
    calls: list[tuple[uuid.UUID, set[uuid.UUID]]] = []
    rows: list[Any] = []

    def __init__(self, db: object) -> None:
        pass

    def get_many_for_business(self, business_id: uuid.UUID, order_ids: Any) -> list[Any]:
        FakeRepository.calls.append((business_id, set(order_ids)))
        return FakeRepository.rows


@pytest.fixture(autouse=True)
def repository(monkeypatch: pytest.MonkeyPatch) -> type[FakeRepository]:
    FakeRepository.calls = []
    FakeRepository.rows = []
    monkeypatch.setattr(orders, "OrderRepository", FakeRepository)
    return FakeRepository


def _order(order_id: uuid.UUID) -> Any:
    return SimpleNamespace(
        id=order_id,
        order_number="ORD-2001",
        status=SimpleNamespace(value="confirmed"),
        customer_name="Asha",
        total_amount=Decimal("99.50"),
        currency="INR",
        created_at=PLACED_AT,
        shipping_address="secret street",
        customer_phone="+910000000000",
    )


def test_no_ids_means_no_query() -> None:
    assert find_order_summaries(object(), uuid.uuid4(), set()) == {}  # type: ignore[arg-type]
    assert FakeRepository.calls == []


def test_summaries_expose_only_the_safe_fields(repository: type[FakeRepository]) -> None:
    order_id = uuid.uuid4()
    business_id = uuid.uuid4()
    repository.rows = [_order(order_id)]
    result = find_order_summaries(object(), business_id, {order_id})  # type: ignore[arg-type]
    assert result == {
        order_id: OrderSummary(
            id=order_id,
            order_number="ORD-2001",
            status="confirmed",
            customer_name="Asha",
            total_amount=Decimal("99.50"),
            currency="INR",
            created_at=PLACED_AT,
        )
    }
    assert not hasattr(result[order_id], "shipping_address")
    assert not hasattr(result[order_id], "customer_phone")
    assert repository.calls == [(business_id, {order_id})]


def test_the_sdk_exports_the_order_helper() -> None:
    assert sdk.find_order_summaries is find_order_summaries
    assert sdk.OrderSummary is OrderSummary
