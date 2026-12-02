import enum
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.booking import (
    CURRENCY_LENGTH,
    NOTE_LENGTH,
    PRICE_PRECISION,
    PRICE_SCALE,
    TAX_PERCENT_PRECISION,
)

PROVIDER_REFUND_ID_LENGTH = 64


class BookingRefundReason(enum.StrEnum):
    CUSTOMER_CANCELLED = "customer_cancelled"
    BUSINESS_CANCELLED = "business_cancelled"
    PAID_AFTER_CANCEL = "paid_after_cancel"


class BookingRefundStatus(enum.StrEnum):
    PENDING = "pending"
    REFUNDED = "refunded"
    NOT_DUE = "not_due"


def _enum_type(enum_cls: type[enum.StrEnum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=True,
        values_callable=lambda members: [member.value for member in members],
    )


class BookingRefund(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "booking_refunds"

    booking_id: Mapped[UUID] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"), unique=True
    )
    reason: Mapped[BookingRefundReason] = mapped_column(
        _enum_type(BookingRefundReason, "booking_refund_reason")
    )
    status: Mapped[BookingRefundStatus] = mapped_column(
        _enum_type(BookingRefundStatus, "booking_refund_status")
    )
    days_before_start: Mapped[int | None] = mapped_column(default=None)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(PRICE_PRECISION, PRICE_SCALE))
    charge_percent: Mapped[Decimal] = mapped_column(Numeric(TAX_PERCENT_PRECISION, PRICE_SCALE))
    charge_amount: Mapped[Decimal] = mapped_column(Numeric(PRICE_PRECISION, PRICE_SCALE))
    charge_tax_amount: Mapped[Decimal] = mapped_column(Numeric(PRICE_PRECISION, PRICE_SCALE))
    calculated_amount: Mapped[Decimal] = mapped_column(Numeric(PRICE_PRECISION, PRICE_SCALE))
    refund_amount: Mapped[Decimal] = mapped_column(Numeric(PRICE_PRECISION, PRICE_SCALE))
    currency: Mapped[str] = mapped_column(String(CURRENCY_LENGTH))
    adjustment_reason: Mapped[str | None] = mapped_column(String(NOTE_LENGTH), default=None)
    provider_refund_id: Mapped[str | None] = mapped_column(
        String(PROVIDER_REFUND_ID_LENGTH), default=None
    )
    refunded_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    refunded_at: Mapped[datetime | None] = mapped_column(default=None)
