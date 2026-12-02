import hashlib
import hmac
import json
from dataclasses import replace
from decimal import Decimal
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    BadGatewayError,
    NotFoundError,
)
from app.core.messages import PaymentMessages
from app.core.payments import (
    CreatedPaymentLink,
    PaymentCallback,
    PaymentLinkRequest,
    PaymentLinkState,
    RazorpayGateway,
)
from app.models.booking import Booking, BookingStatus
from app.models.payment_status import PaymentStatus
from app.models.user import User
from app.services.booking_payment_service import BookingPaymentService, booking_charges
from app.services.payment_event_service import PaymentEventService
from tests.unit.plugins.test_booking_flow import (  # noqa: F401
    BUSINESS,
    CUSTOMER,
    OWNER,
    STRANGER,
    FakeBusinesses,
    FakeNotifier,
    Harness,
    db,
)

SIGNING_SECRET = "callback-secret"
WEBHOOK_SECRET = "webhook-secret"
VALID_SIGNATURE = "valid"
FIRST_LINK_ID = "plink_1"


class FakeGateway:
    name = "razorpay"

    def __init__(self) -> None:
        self.requests: list[PaymentLinkRequest] = []
        self.fail = False
        self.remote_status = "created"
        self.remote_payment_id: str | None = None

    def create_link(self, request: PaymentLinkRequest) -> CreatedPaymentLink:
        if self.fail:
            raise BadGatewayError(PaymentMessages.GATEWAY_FAILED)
        self.requests.append(request)
        return CreatedPaymentLink(link_id=f"plink_{len(self.requests)}", url="https://rzp.io/x")

    def fetch_link(self, link_id: str) -> PaymentLinkState:
        return PaymentLinkState(
            link_id=link_id, status=self.remote_status, payment_id=self.remote_payment_id
        )

    def cancel_link(self, link_id: str) -> PaymentLinkState:
        if self.fail:
            raise BadGatewayError(PaymentMessages.GATEWAY_FAILED)
        self.remote_status = "cancelled"
        return PaymentLinkState(link_id=link_id, status="cancelled", payment_id=None)

    def callback_is_authentic(self, callback: PaymentCallback) -> bool:
        return callback.signature == VALID_SIGNATURE

    def webhook_is_authentic(self, body: bytes, signature: str) -> bool:
        return signature == VALID_SIGNATURE


class PaymentNotifier(FakeNotifier):
    def __init__(self) -> None:
        super().__init__()
        self.paid_for: list[tuple[UUID, UUID]] = []

    def paid(self, booking: Booking, owner_id: UUID, customer: User) -> None:
        self.paid_for.append((owner_id, customer.id))


class NoOrderPayments:
    def settle_link(self, *args: Any) -> None:
        return None


class FakeUsers:
    def get_by_id(self, user_id: UUID) -> User | None:
        return CUSTOMER if user_id == CUSTOMER.id else None


class PaymentHarness:
    def __init__(self, session: Session) -> None:
        self.flow = Harness(session)
        self.flow.provider.item = replace(
            self.flow.provider.item,  # type: ignore[arg-type]
            tax_percent=Decimal("18"),
        )
        self.gateway = FakeGateway()
        self.notifier = PaymentNotifier()
        self.payments = BookingPaymentService(session, self.gateway)
        self.payments._notifier = self.notifier  # type: ignore[assignment]
        self.payments._activity_logs = self.flow.activity  # type: ignore[assignment]
        self.payments._businesses = FakeBusinesses()  # type: ignore[assignment]
        self.payments._users = FakeUsers()  # type: ignore[assignment]
        self.payments._earnings = self.flow.ledger  # type: ignore[assignment]
        self.flow.business._payments = self.payments
        self.events = PaymentEventService(session, self.gateway)
        self.events._bookings = self.payments
        self.events._orders = NoOrderPayments()  # type: ignore[assignment]
        self.events._dues = NoOrderPayments()  # type: ignore[assignment]

    def confirmed(self) -> Any:
        booking = self.flow.place()
        return self.flow.business.confirm(BUSINESS.id, booking.id, OWNER)

    def callback(self, booking: Any, signature: str = VALID_SIGNATURE) -> PaymentCallback:
        return PaymentCallback(
            link_id=FIRST_LINK_ID,
            reference=booking.booking_number,
            status="paid",
            payment_id="pay_123",
            signature=signature,
        )


@pytest.fixture
def harness(db: Session) -> PaymentHarness:  # noqa: F811
    return PaymentHarness(db)


def test_charges_are_price_times_party_size_plus_rounded_tax() -> None:
    booking = Booking(unit_price=Decimal("333.33"), party_size=3, tax_percent=Decimal("18"))
    charges = booking_charges(booking)
    assert (charges.subtotal, charges.tax_amount, charges.total_amount) == (
        Decimal("999.99"),
        Decimal("180.00"),
        Decimal("1179.99"),
    )


def test_confirming_opens_a_payment_link_with_the_fee_and_tax(harness: PaymentHarness) -> None:
    confirmed = harness.confirmed()
    payment = confirmed.payment
    assert confirmed.status == BookingStatus.CONFIRMED
    assert confirmed.tax_percent == Decimal("18")
    assert payment.status == PaymentStatus.PENDING
    assert (payment.subtotal, payment.tax_amount, payment.total_amount) == (
        Decimal("10400.00"),
        Decimal("1872.00"),
        Decimal("12272.00"),
    )
    assert payment.payment_url == "https://rzp.io/x"
    request = harness.gateway.requests[0]
    assert request.amount_minor == 1227200
    assert request.reference == confirmed.booking_number
    assert "2 × 5200.00" in request.description
    assert harness.flow.actions()[-2:] == [
        ActivityAction.BOOKING_CONFIRMED,
        ActivityAction.BOOKING_PAYMENT_LINK_CREATED,
    ]


def test_a_gateway_failure_leaves_the_booking_requested(harness: PaymentHarness) -> None:
    booking = harness.flow.place()
    harness.gateway.fail = True
    with pytest.raises(BadGatewayError):
        harness.flow.business.confirm(BUSINESS.id, booking.id, OWNER)
    assert harness.flow.customer.get_mine(booking.id, CUSTOMER).status == BookingStatus.REQUESTED
    assert harness.flow.actions() == [ActivityAction.BOOKING_REQUESTED]
    assert harness.flow.notifier.responses == []


def test_a_signed_callback_marks_it_paid_once_and_tells_the_owner(
    harness: PaymentHarness,
) -> None:
    confirmed = harness.confirmed()
    with pytest.raises(AuthenticationError):
        harness.events.record_callback(harness.callback(confirmed, signature="forged"))
    paid = harness.events.record_callback(harness.callback(confirmed))
    assert paid.status == PaymentStatus.PAID
    assert paid.subject == "booking"
    assert paid.paid_at is not None
    harness.events.record_callback(harness.callback(confirmed))
    assert harness.notifier.paid_for == [(OWNER.id, CUSTOMER.id)]
    assert harness.flow.actions().count(ActivityAction.BOOKING_PAYMENT_PAID) == 1


def test_a_callback_for_an_unknown_link_is_not_found(harness: PaymentHarness) -> None:
    callback = PaymentCallback("plink_missing", "BK1", "paid", "pay_1", VALID_SIGNATURE)
    with pytest.raises(NotFoundError):
        harness.events.record_callback(callback)


def test_the_webhook_records_expiry_and_ignores_other_events(harness: PaymentHarness) -> None:
    harness.confirmed()
    expired = {
        "event": "payment_link.expired",
        "payload": {"payment_link": {"entity": {"id": FIRST_LINK_ID, "status": "expired"}}},
    }
    with pytest.raises(AuthenticationError):
        harness.events.record_webhook(json.dumps(expired).encode(), "forged")
    harness.events.record_webhook(json.dumps({"event": "order.paid"}).encode(), VALID_SIGNATURE)
    assert ActivityAction.BOOKING_PAYMENT_EXPIRED not in harness.flow.actions()
    harness.events.record_webhook(json.dumps(expired).encode(), VALID_SIGNATURE)
    assert harness.flow.actions()[-1] == ActivityAction.BOOKING_PAYMENT_EXPIRED
    assert harness.notifier.paid_for == []


def test_the_customer_syncs_the_status_from_the_gateway(harness: PaymentHarness) -> None:
    confirmed = harness.confirmed()
    with pytest.raises(AuthorizationError):
        harness.payments.sync_for_customer(confirmed.id, STRANGER)
    pending = harness.payments.sync_for_customer(confirmed.id, CUSTOMER)
    assert pending.payment is not None
    assert pending.payment.status == PaymentStatus.PENDING
    harness.gateway.remote_status = "paid"
    harness.gateway.remote_payment_id = "pay_9"
    synced = harness.payments.sync_for_customer(confirmed.id, CUSTOMER)
    assert synced.payment is not None
    assert synced.payment.status == PaymentStatus.PAID
    assert harness.notifier.paid_for == [(OWNER.id, CUSTOMER.id)]


def test_sync_without_a_payment_link_is_not_found(harness: PaymentHarness) -> None:
    booking = harness.flow.place()
    with pytest.raises(NotFoundError):
        harness.payments.sync_for_customer(booking.id, CUSTOMER)


def _razorpay() -> RazorpayGateway:
    return RazorpayGateway(
        api_base_url="https://api.razorpay.invalid/v1",
        key_id="rzp_test_key",
        key_secret=SIGNING_SECRET,
        webhook_secret=WEBHOOK_SECRET,
        callback_url="https://api.example.invalid/callback",
        timeout_seconds=1,
    )


def _sign(secret: str, message: bytes) -> str:
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def test_razorpay_verifies_callback_and_webhook_signatures() -> None:
    gateway = _razorpay()
    signature = _sign(SIGNING_SECRET, b"plink_1|BK1|paid|pay_1")
    assert gateway.callback_is_authentic(
        PaymentCallback("plink_1", "BK1", "paid", "pay_1", signature)
    )
    assert not gateway.callback_is_authentic(
        PaymentCallback("plink_1", "BK1", "paid", "pay_2", signature)
    )
    body = b'{"event":"payment_link.paid"}'
    assert gateway.webhook_is_authentic(body, _sign(WEBHOOK_SECRET, body))
    assert not gateway.webhook_is_authentic(body, _sign(SIGNING_SECRET, body))
