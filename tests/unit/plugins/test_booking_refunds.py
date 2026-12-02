from dataclasses import replace
from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError
from app.core.messages import BookingMessages
from app.core.timezone import app_now
from app.models.booking import BookingStatus
from app.models.booking_refund import BookingRefundReason, BookingRefundStatus
from app.models.earning import EarningStatus
from app.models.notification import NotificationType
from app.models.payment_status import PaymentStatus
from app.plugins.booking import CancellationTier
from app.repositories.booking_repository import BookingRepository
from app.schemas.booking import BookingCancel
from app.schemas.booking_refund import BookingRefundMarkRefunded
from app.services.booking_refund_policy import (
    PaidAmounts,
    charge_percent_for,
    customer_quote,
    policy_snapshot,
    split_kept_amount,
)
from app.services.booking_refund_service import BookingRefundService
from app.services.earning_ledger import booking_status_for_earnings
from tests.unit.plugins.test_booking_flow import (  # noqa: F401
    BUSINESS,
    CUSTOMER,
    OWNER,
    FakeBusinesses,
    db,
)
from tests.unit.plugins.test_booking_payments import PaymentHarness

TIERS = (
    CancellationTier(min_days_before=2, charge_percent=Decimal("50")),
    CancellationTier(min_days_before=7, charge_percent=Decimal("10")),
)
PAGE = SimpleNamespace(page=1, page_size=20)


class FakeRefundNotifications:
    def __init__(self) -> None:
        self.sent: list[tuple[UUID, NotificationType, str]] = []
        self.reviewer_alerts: list[str] = []

    def notify_booking_refund(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        booking_id: UUID,
        booking_number: str,
        item_name: str,
        amount: str,
    ) -> None:
        self.sent.append((recipient_id, type_, amount))

    def notify_booking_refund_reviewers(
        self,
        actor_id: UUID | None,
        refund_id: UUID,
        booking_number: str,
        item_name: str,
        amount: str,
    ) -> None:
        self.reviewer_alerts.append(amount)


class RefundHarness(PaymentHarness):
    def __init__(self, session: Session) -> None:
        super().__init__(session)
        self.session = session
        self.flow.provider.item = replace(
            self.flow.provider.item,  # type: ignore[arg-type]
            cancellation_tiers=TIERS,
        )
        self.notifications = FakeRefundNotifications()
        self.refunds = BookingRefundService(session)
        self.refunds._notifications = self.notifications  # type: ignore[assignment]
        self.refunds._activity_logs = self.flow.activity  # type: ignore[assignment]
        self.refunds._earnings = self.flow.ledger  # type: ignore[assignment]
        self.refunds._businesses = FakeBusinesses()  # type: ignore[assignment]
        self.payments._refunds = self.refunds
        self.flow.customer._payments = self.payments
        self.flow.customer._refunds = self.refunds
        self.flow.business._refunds = self.refunds

    def paid(self, days_ahead: int = 10) -> Any:
        booking = self.flow.place(start_date=app_now().date() + timedelta(days=days_ahead))
        confirmed = self.flow.business.confirm(BUSINESS.id, booking.id, OWNER)
        self.events.record_callback(self.callback(confirmed))
        return self.flow.customer.get_mine(confirmed.id, CUSTOMER)

    def cancel_as_customer(self, booking: Any) -> Any:
        return self.flow.customer.cancel_mine(booking.id, BookingCancel(), CUSTOMER)

    def stored(self, booking_id: UUID) -> Any:
        return BookingRepository(self.session).get(booking_id)


@pytest.fixture
def harness(db: Session) -> RefundHarness:  # noqa: F811
    return RefundHarness(db)


def test_the_highest_tier_still_reached_sets_the_charge() -> None:
    assert charge_percent_for(TIERS, 10) == Decimal("10")
    assert charge_percent_for(TIERS, 7) == Decimal("10")
    assert charge_percent_for(TIERS, 6) == Decimal("50")
    assert charge_percent_for(TIERS, 2) == Decimal("50")
    assert charge_percent_for(TIERS, 1) == Decimal("100")
    assert charge_percent_for((), 30) == Decimal("100")


def test_the_charge_applies_to_the_package_amount_and_its_tax_is_kept_too() -> None:
    paid = PaidAmounts(Decimal("10000.00"), Decimal("5"), Decimal("10500.00"))
    quote = customer_quote(policy_snapshot(TIERS), paid, 8)
    assert (quote.charge_amount, quote.charge_tax_amount, quote.refund_amount) == (
        Decimal("1000.00"),
        Decimal("50.00"),
        Decimal("9450.00"),
    )
    assert split_kept_amount(Decimal("1050.00"), Decimal("5")) == (
        Decimal("1000.00"),
        Decimal("50.00"),
    )


def test_a_booking_snapshots_the_policy_highest_days_first(harness: RefundHarness) -> None:
    booking = harness.flow.place()
    assert [
        (tier.min_days_before, tier.charge_percent) for tier in booking.cancellation_policy
    ] == [
        (7, Decimal("10")),
        (2, Decimal("50")),
    ]


def test_the_quote_shows_the_refund_for_cancelling_now(harness: RefundHarness) -> None:
    booking = harness.paid(days_ahead=10)
    quote = harness.flow.customer.cancellation_quote(booking.id, CUSTOMER)
    assert quote.can_cancel and quote.paid and quote.days_before_start == 10
    assert (quote.charge_percent, quote.charge_amount, quote.charge_tax_amount) == (
        Decimal("10"),
        Decimal("1040.00"),
        Decimal("187.20"),
    )
    assert quote.refund_amount == Decimal("11044.80")


def test_a_customer_cancelling_a_paid_booking_opens_a_policy_refund(
    harness: RefundHarness,
) -> None:
    booking = harness.paid(days_ahead=10)
    cancelled = harness.cancel_as_customer(booking)
    refund = cancelled.refund
    assert cancelled.status == BookingStatus.CANCELLED
    assert (refund.reason, refund.status) == (
        BookingRefundReason.CUSTOMER_CANCELLED,
        BookingRefundStatus.PENDING,
    )
    assert (refund.paid_amount, refund.refund_amount) == (Decimal("12272.00"), Decimal("11044.80"))
    assert harness.notifications.sent == [
        (CUSTOMER.id, NotificationType.BOOKING_REFUND_PENDING, "11044.80 INR")
    ]
    assert harness.notifications.reviewer_alerts == ["11044.80 INR"]
    assert ActivityAction.BOOKING_REFUND_CREATED in harness.flow.actions()
    assert booking_status_for_earnings(harness.stored(booking.id)) == EarningStatus.PENDING


def test_cancelling_after_every_tier_refunds_nothing(harness: RefundHarness) -> None:
    cancelled = harness.cancel_as_customer(harness.paid(days_ahead=1))
    assert cancelled.refund.status == BookingRefundStatus.NOT_DUE
    assert cancelled.refund.refund_amount == Decimal("0.00")
    assert harness.notifications.sent == [] and harness.notifications.reviewer_alerts == []


def test_a_paid_booking_cannot_be_cancelled_by_the_customer_from_its_start_date(
    harness: RefundHarness,
) -> None:
    booking = harness.paid(days_ahead=0)
    quote = harness.flow.customer.cancellation_quote(booking.id, CUSTOMER)
    assert not quote.can_cancel and quote.blocked_reason == BookingMessages.CANCEL_AFTER_START
    with pytest.raises(ConflictError) as caught:
        harness.cancel_as_customer(booking)
    assert caught.value.message == BookingMessages.CANCEL_AFTER_START


def test_the_business_cancelling_a_paid_booking_refunds_everything(
    harness: RefundHarness,
) -> None:
    booking = harness.paid(days_ahead=1)
    cancelled = harness.flow.business.cancel(BUSINESS.id, booking.id, BookingCancel(), OWNER)
    assert cancelled.refund.reason == BookingRefundReason.BUSINESS_CANCELLED
    assert cancelled.refund.refund_amount == Decimal("12272.00")
    assert cancelled.refund.charge_amount == Decimal("0.00")
    assert booking_status_for_earnings(harness.stored(booking.id)) == EarningStatus.REVERSED


def test_cancelling_with_an_open_payment_link_closes_it_and_opens_no_refund(
    harness: RefundHarness,
) -> None:
    booking = harness.flow.place()
    confirmed = harness.flow.business.confirm(BUSINESS.id, booking.id, OWNER)
    cancelled = harness.cancel_as_customer(confirmed)
    assert cancelled.payment.status == PaymentStatus.CANCELLED
    assert harness.gateway.remote_status == "cancelled"
    assert cancelled.refund is None


def test_a_payment_that_won_the_race_is_refunded_by_the_policy(harness: RefundHarness) -> None:
    booking = harness.flow.place()
    confirmed = harness.flow.business.confirm(BUSINESS.id, booking.id, OWNER)
    harness.gateway.fail = True
    harness.gateway.remote_status = "paid"
    harness.gateway.remote_payment_id = "pay_race"
    cancelled = harness.cancel_as_customer(confirmed)
    assert cancelled.payment.status == PaymentStatus.PAID
    assert cancelled.refund.reason == BookingRefundReason.CUSTOMER_CANCELLED
    assert cancelled.refund.status == BookingRefundStatus.PENDING


def test_a_link_that_cannot_be_closed_blocks_the_cancel(harness: RefundHarness) -> None:
    booking = harness.flow.place()
    confirmed = harness.flow.business.confirm(BUSINESS.id, booking.id, OWNER)
    harness.gateway.fail = True
    with pytest.raises(ConflictError) as caught:
        harness.cancel_as_customer(confirmed)
    assert caught.value.message == BookingMessages.PAYMENT_STILL_OPEN
    assert harness.stored(confirmed.id).status == BookingStatus.CONFIRMED


def test_a_payment_arriving_after_cancellation_is_refunded_in_full(
    harness: RefundHarness,
) -> None:
    booking = harness.flow.place()
    confirmed = harness.flow.business.confirm(BUSINESS.id, booking.id, OWNER)
    BookingRepository(harness.session).transition(
        confirmed.id,
        {BookingStatus.CONFIRMED},
        BookingStatus.CANCELLED,
        CUSTOMER.id,
        None,
        app_now(),
    )
    harness.session.commit()
    harness.events.record_callback(harness.callback(confirmed))
    refund = harness.stored(confirmed.id).refund
    assert refund.reason == BookingRefundReason.PAID_AFTER_CANCEL
    assert refund.refund_amount == Decimal("12272.00")
    assert harness.notifier.paid_for == []
    assert harness.notifications.sent[0][1] == NotificationType.BOOKING_REFUND_PENDING


def test_an_admin_marks_the_refund_done_once(harness: RefundHarness) -> None:
    cancelled = harness.cancel_as_customer(harness.paid(days_ahead=10))
    listed, total = harness.refunds.list(BookingRefundStatus.PENDING, PAGE)  # type: ignore[arg-type]
    assert total == 1 and listed[0].provider_payment_id == "pay_123"
    done = harness.refunds.mark_refunded(
        cancelled.refund.id, BookingRefundMarkRefunded(provider_refund_id="rfnd_1"), OWNER
    )
    assert (done.status, done.refund_amount, done.provider_refund_id) == (
        BookingRefundStatus.REFUNDED,
        Decimal("11044.80"),
        "rfnd_1",
    )
    assert [kind for _, kind, _ in harness.notifications.sent[-2:]] == [
        NotificationType.BOOKING_REFUNDED,
        NotificationType.BOOKING_REFUND_COMPLETED,
    ]
    assert booking_status_for_earnings(harness.stored(cancelled.id)) == EarningStatus.AVAILABLE
    with pytest.raises(ConflictError):
        harness.refunds.mark_refunded(
            cancelled.refund.id, BookingRefundMarkRefunded(provider_refund_id="rfnd_2"), OWNER
        )


def test_an_adjusted_refund_needs_a_reason_and_cannot_exceed_the_payment(
    harness: RefundHarness,
) -> None:
    refund_id = harness.cancel_as_customer(harness.paid(days_ahead=10)).refund.id
    with pytest.raises(BusinessRuleError):
        harness.refunds.mark_refunded(
            refund_id,
            BookingRefundMarkRefunded(provider_refund_id="r", refund_amount=Decimal("12000")),
            OWNER,
        )
    with pytest.raises(BusinessRuleError):
        harness.refunds.mark_refunded(
            refund_id,
            BookingRefundMarkRefunded(
                provider_refund_id="r", refund_amount=Decimal("13000"), adjustment_reason="x"
            ),
            OWNER,
        )
    done = harness.refunds.mark_refunded(
        refund_id,
        BookingRefundMarkRefunded(
            provider_refund_id="r",
            refund_amount=Decimal("12272.00"),
            adjustment_reason="Goodwill",
        ),
        OWNER,
    )
    assert done.adjustment_reason == "Goodwill"
    assert (done.charge_amount, done.charge_tax_amount) == (Decimal("0.00"), Decimal("0.00"))
