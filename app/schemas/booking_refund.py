from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.booking import NOTE_LENGTH, Booking, BookingStatus
from app.models.booking_refund import (
    PROVIDER_REFUND_ID_LENGTH,
    BookingRefund,
    BookingRefundReason,
    BookingRefundStatus,
)
from app.schemas.base import BaseReadSchema
from app.schemas.validators import NonBlankStr

MAX_REFUND_AMOUNT = Decimal("9999999999.99")


class CancellationTierRead(BaseModel):
    min_days_before: int
    charge_percent: Decimal


class BookingRefundRead(BaseReadSchema):
    id: UUID
    reason: BookingRefundReason
    status: BookingRefundStatus
    days_before_start: int | None
    paid_amount: Decimal
    charge_percent: Decimal
    charge_amount: Decimal
    charge_tax_amount: Decimal
    refund_amount: Decimal
    currency: str
    adjustment_reason: str | None
    provider_refund_id: str | None
    refunded_at: datetime | None
    created_at: datetime


class CancellationQuoteRead(BaseModel):
    booking_id: UUID
    can_cancel: bool
    blocked_reason: str | None
    paid: bool
    days_before_start: int
    charge_percent: Decimal
    charge_amount: Decimal
    charge_tax_amount: Decimal
    refund_amount: Decimal
    currency: str
    cancellation_policy: list[CancellationTierRead]


class BookingRefundListQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: BookingRefundStatus | None = None


class BookingRefundAdminRead(BookingRefundRead):
    booking_id: UUID
    booking_number: str
    booking_status: BookingStatus
    plugin_key: str
    item_name: str
    business_id: UUID
    customer_id: UUID
    customer_name: str
    customer_phone: str
    start_date: date
    provider_payment_id: str | None
    calculated_amount: Decimal
    refunded_by: UUID | None

    @classmethod
    def of(cls, refund: BookingRefund, booking: Booking) -> Self:
        return cls(
            **{name: getattr(refund, name) for name in BookingRefundRead.model_fields},
            booking_id=booking.id,
            booking_number=booking.booking_number,
            booking_status=booking.status,
            plugin_key=booking.plugin_key,
            item_name=booking.item_name,
            business_id=booking.business_id,
            customer_id=booking.customer_id,
            customer_name=booking.customer_name,
            customer_phone=booking.customer_phone,
            start_date=booking.start_date,
            provider_payment_id=(
                booking.payment.provider_payment_id if booking.payment is not None else None
            ),
            calculated_amount=refund.calculated_amount,
            refunded_by=refund.refunded_by,
        )


class BookingRefundMarkRefunded(BaseModel):
    provider_refund_id: Annotated[NonBlankStr, Field(max_length=PROVIDER_REFUND_ID_LENGTH)]
    refund_amount: (
        Annotated[Decimal, Field(gt=0, le=MAX_REFUND_AMOUNT, decimal_places=2)] | None
    ) = None
    adjustment_reason: Annotated[NonBlankStr, Field(max_length=NOTE_LENGTH)] | None = None
