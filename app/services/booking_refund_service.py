from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import BookingMessages, BookingRefundMessages
from app.core.timezone import app_now
from app.models.booking import CUSTOMER_CANCELLABLE_STATUSES, Booking
from app.models.booking_payment import BookingPayment
from app.models.booking_refund import BookingRefund, BookingRefundReason, BookingRefundStatus
from app.models.notification import NotificationType
from app.models.payment_status import PaymentStatus
from app.models.user import User
from app.repositories.booking_refund_repository import BookingRefundRepository
from app.repositories.booking_repository import BookingRepository
from app.repositories.business_repository import BusinessRepository
from app.schemas.booking_refund import (
    BookingRefundAdminRead,
    BookingRefundMarkRefunded,
    CancellationQuoteRead,
    CancellationTierRead,
)
from app.schemas.pagination import PaginationParams
from app.services.activity_log_service import ActivityLogService
from app.services.booking_refund_policy import (
    ZERO,
    PaidAmounts,
    RefundQuote,
    customer_quote,
    days_before_start,
    full_refund_quote,
    policy_tiers,
    split_kept_amount,
)
from app.services.earning_ledger import EarningLedger
from app.services.notification_service import NotificationService

ENTITY_TYPE = "booking_refund"


def paid_payment(booking: Booking) -> BookingPayment | None:
    payment = booking.payment
    if payment is None or payment.status != PaymentStatus.PAID:
        return None
    return payment


def _paid_amounts(payment: BookingPayment) -> PaidAmounts:
    return PaidAmounts(payment.subtotal, payment.tax_percent, payment.total_amount)


def _money(amount: Decimal, currency: str) -> str:
    return f"{amount} {currency}"


def customer_cancel_block(booking: Booking, today: date) -> str | None:
    if booking.status not in CUSTOMER_CANCELLABLE_STATUSES:
        return BookingMessages.NOT_CANCELLABLE
    if paid_payment(booking) is not None and days_before_start(booking.start_date, today) <= 0:
        return BookingMessages.CANCEL_AFTER_START
    return None


class BookingRefundService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._refunds = BookingRefundRepository(db)
        self._bookings = BookingRepository(db)
        self._businesses = BusinessRepository(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)
        self._earnings = EarningLedger(db)

    def quote(self, booking: Booking, today: date) -> CancellationQuoteRead:
        days = days_before_start(booking.start_date, today)
        payment = paid_payment(booking)
        refund = (
            customer_quote(booking.cancellation_policy, _paid_amounts(payment), days)
            if payment is not None
            else RefundQuote(days, ZERO, ZERO, ZERO, ZERO)
        )
        blocked = customer_cancel_block(booking, today)
        return CancellationQuoteRead(
            booking_id=booking.id,
            can_cancel=blocked is None,
            blocked_reason=blocked,
            paid=payment is not None,
            days_before_start=days,
            charge_percent=refund.charge_percent,
            charge_amount=refund.charge_amount,
            charge_tax_amount=refund.charge_tax_amount,
            refund_amount=refund.refund_amount,
            currency=booking.currency,
            cancellation_policy=[
                CancellationTierRead(
                    min_days_before=tier.min_days_before, charge_percent=tier.charge_percent
                )
                for tier in policy_tiers(booking.cancellation_policy)
            ],
        )

    def open_for_cancellation(
        self, booking: Booking, reason: BookingRefundReason, today: date
    ) -> BookingRefund | None:
        payment = paid_payment(booking)
        if payment is None or self._refunds.for_booking(booking.id) is not None:
            return None
        days = days_before_start(booking.start_date, today)
        amounts = _paid_amounts(payment)
        quote = (
            customer_quote(booking.cancellation_policy, amounts, days)
            if reason == BookingRefundReason.CUSTOMER_CANCELLED
            else full_refund_quote(amounts, days)
        )
        return self._refunds.add(
            BookingRefund(
                booking_id=booking.id,
                reason=reason,
                status=(
                    BookingRefundStatus.PENDING
                    if quote.refund_amount > ZERO
                    else BookingRefundStatus.NOT_DUE
                ),
                days_before_start=quote.days_before_start,
                paid_amount=amounts.total,
                charge_percent=quote.charge_percent,
                charge_amount=quote.charge_amount,
                charge_tax_amount=quote.charge_tax_amount,
                calculated_amount=quote.refund_amount,
                refund_amount=quote.refund_amount,
                currency=payment.currency,
            )
        )

    def announce_opened(self, booking_id: UUID, actor: User | None) -> None:
        booking = self._bookings.get(booking_id)
        refund = booking.refund if booking is not None else None
        if booking is None or refund is None:
            return
        self._log(actor, ActivityAction.BOOKING_REFUND_CREATED, refund, booking)
        if refund.status != BookingRefundStatus.PENDING:
            return
        amount = _money(refund.refund_amount, refund.currency)
        actor_id = actor.id if actor is not None else None
        self._notifications.notify_booking_refund(
            booking.customer_id,
            actor_id,
            NotificationType.BOOKING_REFUND_PENDING,
            booking.id,
            booking.booking_number,
            booking.item_name,
            amount,
        )
        self._notifications.notify_booking_refund_reviewers(
            actor_id, refund.id, booking.booking_number, booking.item_name, amount
        )

    def list(
        self, status: BookingRefundStatus | None, params: PaginationParams
    ) -> tuple[list[BookingRefundAdminRead], int]:
        refunds, total = self._refunds.list(status, params)
        return [self._admin_read(refund) for refund in refunds], total

    def get(self, refund_id: UUID) -> BookingRefundAdminRead:
        return self._admin_read(self._require(refund_id))

    def mark_refunded(
        self, refund_id: UUID, payload: BookingRefundMarkRefunded, actor: User
    ) -> BookingRefundAdminRead:
        refund = self._require(refund_id)
        if refund.status != BookingRefundStatus.PENDING:
            raise ConflictError(BookingRefundMessages.NOT_PENDING)
        amount = payload.refund_amount or refund.calculated_amount
        if amount > refund.paid_amount:
            raise BusinessRuleError(
                BookingRefundMessages.AMOUNT_ABOVE_PAID.format(
                    paid=_money(refund.paid_amount, refund.currency)
                )
            )
        adjusted = amount != refund.calculated_amount
        if adjusted and payload.adjustment_reason is None:
            raise BusinessRuleError(
                BookingRefundMessages.ADJUSTMENT_REASON_REQUIRED.format(
                    calculated=_money(refund.calculated_amount, refund.currency)
                )
            )
        booking = self._booking_of(refund)
        charge_amount, charge_tax_amount = self._kept_split(refund, booking, amount)
        moved = self._refunds.mark_refunded(
            refund.id,
            amount,
            charge_amount,
            charge_tax_amount,
            payload.adjustment_reason if adjusted else None,
            payload.provider_refund_id,
            actor.id,
            app_now(),
        )
        if not moved:
            self._db.rollback()
            raise ConflictError(BookingRefundMessages.NOT_PENDING)
        self._db.commit()
        saved = self._require(refund.id)
        self._log(actor, ActivityAction.BOOKING_REFUND_COMPLETED, saved, booking)
        self._earnings.sync_booking(booking.id, actor)
        self._announce_completed(saved, booking, actor)
        return BookingRefundAdminRead.of(saved, self._booking_of(saved))

    def _kept_split(
        self, refund: BookingRefund, booking: Booking, amount: Decimal
    ) -> tuple[Decimal, Decimal]:
        if amount == refund.calculated_amount:
            return refund.charge_amount, refund.charge_tax_amount
        return split_kept_amount(refund.paid_amount - amount, booking.tax_percent)

    def _announce_completed(self, refund: BookingRefund, booking: Booking, actor: User) -> None:
        amount = _money(refund.refund_amount, refund.currency)
        self._notifications.notify_booking_refund(
            booking.customer_id,
            actor.id,
            NotificationType.BOOKING_REFUNDED,
            booking.id,
            booking.booking_number,
            booking.item_name,
            amount,
        )
        business = self._businesses.get_by_id(booking.business_id)
        if business is not None:
            self._notifications.notify_booking_refund(
                business.owner_id,
                actor.id,
                NotificationType.BOOKING_REFUND_COMPLETED,
                booking.id,
                booking.booking_number,
                booking.item_name,
                amount,
            )

    def _admin_read(self, refund: BookingRefund) -> BookingRefundAdminRead:
        return BookingRefundAdminRead.of(refund, self._booking_of(refund))

    def _require(self, refund_id: UUID) -> BookingRefund:
        refund = self._refunds.get(refund_id)
        if refund is None:
            raise NotFoundError(BookingRefundMessages.NOT_FOUND)
        return refund

    def _booking_of(self, refund: BookingRefund) -> Booking:
        booking = self._bookings.get(refund.booking_id)
        if booking is None:
            raise NotFoundError(BookingRefundMessages.NOT_FOUND)
        return booking

    def _log(
        self, actor: User | None, action: str, refund: BookingRefund, booking: Booking
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=refund.id,
            metadata={
                "booking_id": str(booking.id),
                "booking_number": booking.booking_number,
                "reason": refund.reason.value,
                "status": refund.status.value,
                "refund_amount": str(refund.refund_amount),
            },
        )
