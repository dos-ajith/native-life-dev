from collections.abc import Iterator
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi import BackgroundTasks
from pydantic import ValidationError
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.activity_actions import ActivityAction
from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)
from app.core.messages import BookingMessages
from app.core.timezone import app_now
from app.models.booking import Booking, BookingStatus
from app.models.booking_payment import BookingPayment
from app.models.booking_refund import BookingRefund
from app.models.business import BusinessStatus
from app.models.notification import NotificationType
from app.models.user import User
from app.plugins.booking import BookableItem, BookingProvider
from app.plugins.context import PluginContext
from app.plugins.errors import PluginError
from app.plugins.manifest import parse_manifest
from app.schemas.booking import BookingCancel, BookingCreate, BookingReject
from app.services.booking_provider_resolver import (
    BookingProviderResolver,
    ResolvedBookingProvider,
)
from app.services.booking_service import BookingService
from app.services.business_booking_service import BusinessBookingService
from app.services.finance_settings_service import Charge, CheckoutCharges, FeeKind, percent_of
from tests.unit.plugins.conftest import manifest_toml
from tests.unit.plugins.fakes import FakeActivityLog

CUSTOMER = User(id=uuid4(), first_name="Asha", last_name="Nair")
OWNER = User(id=uuid4(), first_name="Owner", last_name="One")
STRANGER = User(id=uuid4(), first_name="Other", last_name="User")
BUSINESS = SimpleNamespace(id=uuid4(), owner_id=OWNER.id, status=BusinessStatus.ACTIVE)
ITEM_ID = uuid4()


class FakeProvider(BookingProvider):
    def __init__(self) -> None:
        self.item: BookableItem | None = BookableItem(
            id=ITEM_ID,
            name="Munnar Escape",
            price=Decimal("5200.00"),
            currency="INR",
            is_active=True,
            original_price=Decimal("6000.00"),
        )

    def find_bookable(self, db: Session, business_id: UUID, item_id: UUID) -> BookableItem | None:
        return self.item if item_id == ITEM_ID else None


class FakeResolver:
    def __init__(self, provider: FakeProvider | None) -> None:
        self.provider = provider

    def provider_for(self, business_id: UUID) -> ResolvedBookingProvider:
        if self.provider is None:
            raise BusinessRuleError(BookingMessages.UNAVAILABLE)
        return ResolvedBookingProvider("packages", self.provider)


class FakeNotifier:
    def __init__(self) -> None:
        self.requested_for: list[UUID] = []
        self.responses: list[tuple[UUID, NotificationType, str | None]] = []

    def requested(self, booking: Booking, owner_id: UUID, actor: User, tasks: Any) -> None:
        self.requested_for.append(owner_id)

    def responded(
        self,
        booking: Booking,
        recipient_id: UUID,
        actor: User,
        type_: NotificationType,
        note: str | None,
    ) -> None:
        self.responses.append((recipient_id, type_, note))


class FakeLedger:
    def __init__(self) -> None:
        self.bookings: list[UUID] = []

    def sync_booking(self, booking_id: UUID, actor: User | None) -> None:
        self.bookings.append(booking_id)


class FixedFinanceSettings:
    percent = Decimal("10.00")

    def charges_for(self, kind: FeeKind, subtotal: Decimal) -> CheckoutCharges:
        charge = Charge(percent=self.percent, amount=percent_of(subtotal, self.percent))
        return CheckoutCharges(
            platform_fee=charge, commission=charge, gateway_charge_percent=self.percent
        )


class FakeBusinesses:
    def get_by_id(self, business_id: UUID) -> Any:
        return BUSINESS if business_id == BUSINESS.id else None

    def get(self, business_id: UUID) -> Any:
        if business_id != BUSINESS.id:
            raise NotFoundError("missing")
        return BUSINESS

    def get_for_actor(self, business_id: UUID, actor: User) -> Any:
        return self.get(business_id)


@pytest.fixture
def db() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Booking.__table__.create(engine)  # type: ignore[attr-defined]
    BookingPayment.__table__.create(engine)  # type: ignore[attr-defined]
    BookingRefund.__table__.create(engine)  # type: ignore[attr-defined]
    with sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    engine.dispose()


class Harness:
    def __init__(self, db: Session) -> None:
        self.provider = FakeProvider()
        self.notifier = FakeNotifier()
        self.activity = FakeActivityLog()
        self.ledger = FakeLedger()
        self.customer = BookingService(db)
        self.business = BusinessBookingService(db)
        for service in (self.customer, self.business):
            service._notifier = self.notifier  # type: ignore[assignment]
            service._activity_logs = self.activity  # type: ignore[assignment]
            service._earnings = self.ledger  # type: ignore[assignment]
        self.customer._finance = FixedFinanceSettings()  # type: ignore[assignment]
        self.customer._businesses = FakeBusinesses()  # type: ignore[assignment]
        self.customer._providers = FakeResolver(self.provider)  # type: ignore[assignment]
        self.business._businesses = FakeBusinesses()  # type: ignore[assignment]

    def payload(self, **overrides: Any) -> BookingCreate:
        values: dict[str, Any] = {
            "item_id": ITEM_ID,
            "start_date": date.today() + timedelta(days=10),
            "party_size": 2,
            "customer_name": "Asha Nair",
            "customer_phone": "+919876543210",
            **overrides,
        }
        return BookingCreate(**values)

    def place(self, **overrides: Any) -> Any:
        return self.customer.place(
            BUSINESS.id, self.payload(**overrides), CUSTOMER, BackgroundTasks()
        )

    def actions(self) -> list[str]:
        return [entry["action"] for entry in self.activity.entries]


@pytest.fixture
def harness(db: Session) -> Harness:
    return Harness(db)


def test_a_request_is_stored_with_a_price_snapshot_and_notifies_the_owner(
    harness: Harness,
) -> None:
    booking = harness.place(note="Window seat")
    assert booking.status == BookingStatus.REQUESTED
    assert booking.booking_number.startswith("BK")
    assert (booking.unit_price, booking.original_price) == (Decimal("5200.00"), Decimal("6000.00"))
    assert (booking.plugin_key, booking.item_name, booking.party_size) == (
        "packages",
        "Munnar Escape",
        2,
    )
    assert booking.customer_id == CUSTOMER.id and booking.business_id == BUSINESS.id
    assert harness.notifier.requested_for == [OWNER.id]
    assert harness.actions() == [ActivityAction.BOOKING_REQUESTED]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ("inactive", BookingMessages.BUSINESS_NOT_ACTIVE),
        ("own", BookingMessages.OWN_BUSINESS),
        ("past", BookingMessages.START_IN_PAST),
        ("no_provider", BookingMessages.UNAVAILABLE),
        ("no_item", BookingMessages.ITEM_UNAVAILABLE),
        ("unpublished", BookingMessages.ITEM_UNAVAILABLE),
    ],
)
def test_invalid_requests_are_refused_and_nothing_is_logged_or_sent(
    harness: Harness, monkeypatch: pytest.MonkeyPatch, change: str, message: str
) -> None:
    overrides: dict[str, Any] = {}
    actor = CUSTOMER
    if change == "inactive":
        monkeypatch.setattr(BUSINESS, "status", BusinessStatus.INACTIVE)
    elif change == "own":
        actor = OWNER
    elif change == "past":
        overrides["start_date"] = app_now().date() - timedelta(days=1)
    elif change == "no_provider":
        harness.customer._providers = FakeResolver(None)  # type: ignore[assignment]
    elif change == "no_item":
        overrides["item_id"] = uuid4()
    else:
        assert harness.provider.item is not None
        harness.provider.item = BookableItem(
            id=ITEM_ID, name="x", price=Decimal(1), currency="INR", is_active=False
        )
    with pytest.raises(BusinessRuleError) as caught:
        harness.customer.place(BUSINESS.id, harness.payload(**overrides), actor, BackgroundTasks())
    assert caught.value.message == message
    assert harness.notifier.requested_for == [] and harness.actions() == []


def test_the_payload_is_validated() -> None:
    base: dict[str, Any] = {
        "item_id": ITEM_ID,
        "start_date": date.today(),
        "party_size": 1,
        "customer_name": "A",
        "customer_phone": "1",
    }
    BookingCreate(**base)
    for bad in (
        {"party_size": 0},
        {"party_size": 101},
        {"end_date": date.today() - timedelta(days=1)},
        {"customer_name": "  "},
        {"note": "x" * 501},
    ):
        with pytest.raises(ValidationError):
            BookingCreate(**{**base, **bad})
    with pytest.raises(ValidationError):
        BookingReject(note="   ")


def test_the_customer_lists_and_reads_only_their_own_bookings(harness: Harness) -> None:
    mine = harness.place()
    items, total = harness.customer.list_mine(
        CUSTOMER,
        None,
        SimpleNamespace(page=1, page_size=10),  # type: ignore[arg-type]
    )
    assert total == 1 and items[0].id == mine.id
    assert harness.customer.list_mine(
        STRANGER,
        None,
        SimpleNamespace(page=1, page_size=10),  # type: ignore[arg-type]
    ) == ([], 0)
    assert harness.customer.get_mine(mine.id, CUSTOMER).id == mine.id
    with pytest.raises(AuthorizationError):
        harness.customer.get_mine(mine.id, STRANGER)
    with pytest.raises(NotFoundError):
        harness.customer.get_mine(uuid4(), CUSTOMER)


def test_the_owner_confirms_once_and_the_customer_is_told(harness: Harness) -> None:
    booking = harness.place()
    confirmed = harness.business.confirm(BUSINESS.id, booking.id, OWNER)
    assert confirmed.status == BookingStatus.CONFIRMED
    assert harness.notifier.responses == [(CUSTOMER.id, NotificationType.BOOKING_CONFIRMED, None)]
    with pytest.raises(ConflictError):
        harness.business.confirm(BUSINESS.id, booking.id, OWNER)
    assert len(harness.notifier.responses) == 1
    assert harness.actions()[-1] == ActivityAction.BOOKING_CONFIRMED


def test_the_owner_rejects_with_a_note_and_cannot_then_confirm(harness: Harness) -> None:
    booking = harness.place()
    rejected = harness.business.reject(
        BUSINESS.id, booking.id, BookingReject(note="Fully booked"), OWNER
    )
    assert rejected.status == BookingStatus.REJECTED and rejected.response_note == "Fully booked"
    assert harness.notifier.responses == [
        (CUSTOMER.id, NotificationType.BOOKING_REJECTED, "Fully booked")
    ]
    with pytest.raises(ConflictError):
        harness.business.confirm(BUSINESS.id, booking.id, OWNER)


def test_only_the_business_owner_can_respond(harness: Harness) -> None:
    booking = harness.place()
    for call in (
        lambda: harness.business.confirm(BUSINESS.id, booking.id, STRANGER),
        lambda: harness.business.reject(BUSINESS.id, booking.id, BookingReject(note="n"), STRANGER),
        lambda: harness.business.cancel(BUSINESS.id, booking.id, BookingCancel(), STRANGER),
        lambda: harness.business.complete(BUSINESS.id, booking.id, CUSTOMER),
    ):
        with pytest.raises(AuthorizationError) as caught:
            call()
        assert caught.value.message == BookingMessages.NOT_BUSINESS_OWNER
    assert harness.notifier.responses == []


def test_a_booking_of_another_business_is_not_found(harness: Harness) -> None:
    booking = harness.place()
    other = uuid4()
    harness.business._businesses = SimpleNamespace(  # type: ignore[assignment]
        get=lambda business_id: SimpleNamespace(id=other, owner_id=OWNER.id),
        get_for_actor=lambda business_id, actor: SimpleNamespace(id=other, owner_id=OWNER.id),
    )
    with pytest.raises(NotFoundError):
        harness.business.confirm(other, booking.id, OWNER)


def test_complete_and_owner_cancel_need_a_confirmed_booking(harness: Harness) -> None:
    booking = harness.place()
    with pytest.raises(ConflictError):
        harness.business.complete(BUSINESS.id, booking.id, OWNER)
    with pytest.raises(ConflictError):
        harness.business.cancel(BUSINESS.id, booking.id, BookingCancel(), OWNER)
    harness.business.confirm(BUSINESS.id, booking.id, OWNER)
    done = harness.business.complete(BUSINESS.id, booking.id, OWNER)
    assert done.status == BookingStatus.COMPLETED
    assert harness.notifier.responses[-1][1] == NotificationType.BOOKING_COMPLETED
    other = harness.place()
    harness.business.confirm(BUSINESS.id, other.id, OWNER)
    cancelled = harness.business.cancel(BUSINESS.id, other.id, BookingCancel(reason="Storm"), OWNER)
    assert cancelled.status == BookingStatus.CANCELLED
    assert harness.notifier.responses[-1] == (
        CUSTOMER.id,
        NotificationType.BOOKING_CANCELLED,
        "Storm",
    )


def test_the_customer_cancels_until_the_trip_is_done(harness: Harness) -> None:
    requested = harness.place()
    cancelled = harness.customer.cancel_mine(
        requested.id, BookingCancel(reason="Plans changed"), CUSTOMER
    )
    assert cancelled.status == BookingStatus.CANCELLED
    with pytest.raises(ConflictError):
        harness.customer.cancel_mine(requested.id, BookingCancel(), CUSTOMER)
    confirmed = harness.place()
    harness.business.confirm(BUSINESS.id, confirmed.id, OWNER)
    assert (
        harness.customer.cancel_mine(confirmed.id, BookingCancel(), CUSTOMER).status
        == BookingStatus.CANCELLED
    )
    finished = harness.place()
    harness.business.confirm(BUSINESS.id, finished.id, OWNER)
    harness.business.complete(BUSINESS.id, finished.id, OWNER)
    with pytest.raises(ConflictError):
        harness.customer.cancel_mine(finished.id, BookingCancel(), CUSTOMER)
    with pytest.raises(AuthorizationError):
        harness.customer.cancel_mine(requested.id, BookingCancel(), STRANGER)


def test_the_business_lists_its_bookings_by_status(harness: Harness) -> None:
    first, second = harness.place(), harness.place()
    harness.business.confirm(BUSINESS.id, second.id, OWNER)
    params = SimpleNamespace(page=1, page_size=10)
    everything, total = harness.business.list_bookings(BUSINESS.id, None, params, OWNER)  # type: ignore[arg-type]
    assert total == 2 and {item.id for item in everything} == {first.id, second.id}
    waiting, _ = harness.business.list_bookings(BUSINESS.id, BookingStatus.REQUESTED, params, OWNER)  # type: ignore[arg-type]
    assert [item.id for item in waiting] == [first.id]


def test_a_plugin_can_register_one_booking_provider_only() -> None:
    manifest = parse_manifest(manifest_toml("stays").encode())
    context = PluginContext(manifest)
    provider = FakeProvider()
    context.register_booking_provider(provider)
    with pytest.raises(PluginError):
        context.register_booking_provider(FakeProvider())
    assert context.close().booking_provider is provider


def test_without_a_serving_plugin_a_business_takes_no_bookings() -> None:
    resolver = BookingProviderResolver.__new__(BookingProviderResolver)
    resolver._registry = SimpleNamespace(plugins=())  # type: ignore[assignment]
    with pytest.raises(BusinessRuleError) as caught:
        resolver.provider_for(uuid4())
    assert caught.value.message == BookingMessages.UNAVAILABLE


def test_a_request_snapshots_the_platform_fee_on_the_subtotal(harness: Harness) -> None:
    booking = harness.place(party_size=2)

    assert booking.platform_fee_percent == Decimal("10.00")
    assert booking.platform_fee_amount == Decimal("1040.00")
    assert booking.commission_amount == Decimal("1040.00")
    assert booking.gateway_charge_percent == Decimal("10.00")


def test_completing_or_cancelling_a_booking_syncs_its_earnings(harness: Harness) -> None:
    completed = harness.place()
    harness.business.confirm(BUSINESS.id, completed.id, OWNER)
    harness.business.complete(BUSINESS.id, completed.id, OWNER)
    cancelled = harness.place()
    harness.customer.cancel_mine(cancelled.id, BookingCancel(), CUSTOMER)

    assert harness.ledger.bookings == [completed.id, cancelled.id]
