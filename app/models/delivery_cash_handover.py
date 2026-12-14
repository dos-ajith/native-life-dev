from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.order import LINE_TOTAL_PRECISION, PRICE_SCALE

CURRENCY_LENGTH = 3


class DeliveryCashHandover(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "delivery_cash_handovers"
    __table_args__ = (
        Index("ix_delivery_cash_handovers_promoter_id", "promoter_id"),
        Index("ix_delivery_cash_handovers_courier_id", "courier_id"),
    )

    promoter_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    courier_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(LINE_TOTAL_PRECISION, PRICE_SCALE))
    currency: Mapped[str] = mapped_column(String(CURRENCY_LENGTH))
    collection_count: Mapped[int] = mapped_column(Integer())
    received_at: Mapped[datetime]
    recorded_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    record_reason: Mapped[str | None] = mapped_column(Text(), default=None)
