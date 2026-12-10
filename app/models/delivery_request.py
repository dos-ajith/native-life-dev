import enum
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, Numeric, SmallInteger, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.order import LINE_TOTAL_PRECISION, PRICE_SCALE, DeliveryOption

PROOF_PATH_LENGTH = 512
DISTANCE_KM_PRECISION = 8
DISTANCE_KM_SCALE = 2


class DeliveryRequestStatus(enum.StrEnum):
    REQUESTED = "requested"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
    DELIVERED = "delivered"
    AWAITING_PAYMENT = "awaiting_payment"
    FAILED = "failed"


ACTIVE_REQUEST_STATUSES = frozenset(
    {DeliveryRequestStatus.REQUESTED, DeliveryRequestStatus.ACCEPTED}
)


class DeliveryRequest(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "delivery_requests"
    __table_args__ = (
        Index(
            "uq_delivery_requests_one_active_per_order",
            "order_id",
            unique=True,
            postgresql_where=text("status IN ('requested', 'accepted')"),
        ),
        Index("ix_delivery_requests_promoter_id_status", "promoter_id", "status"),
        Index("ix_delivery_requests_route_id_delivery_date", "route_id", "delivery_date"),
        Index("ix_delivery_requests_courier_id_delivery_date", "courier_id", "delivery_date"),
    )

    order_id: Mapped[UUID] = mapped_column(ForeignKey("orders.id", ondelete="CASCADE"))
    option: Mapped[DeliveryOption] = mapped_column(
        Enum(
            DeliveryOption,
            name="delivery_option",
            native_enum=True,
            create_type=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        )
    )
    delivery_date: Mapped[date]
    route_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("delivery_routes.id", ondelete="SET NULL"), default=None
    )
    promoter_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    status: Mapped[DeliveryRequestStatus] = mapped_column(
        Enum(
            DeliveryRequestStatus,
            name="delivery_request_status",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=DeliveryRequestStatus.REQUESTED,
    )
    expires_at: Mapped[datetime]
    decided_at: Mapped[datetime | None] = mapped_column(default=None)
    escalated_at: Mapped[datetime | None] = mapped_column(default=None)
    passed_over_promoter_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    started_at: Mapped[datetime | None] = mapped_column(default=None)
    delivered_at: Mapped[datetime | None] = mapped_column(default=None)
    held_at: Mapped[datetime | None] = mapped_column(default=None)
    held_notify_promoter_ids: Mapped[list[str] | None] = mapped_column(JSONB, default=None)
    handover_otp_version: Mapped[int] = mapped_column(
        SmallInteger(), default=0, server_default=text("0")
    )
    handover_otp_attempts: Mapped[int] = mapped_column(
        SmallInteger(), default=0, server_default=text("0")
    )
    picked_up_at: Mapped[datetime | None] = mapped_column(default=None)
    returned_at: Mapped[datetime | None] = mapped_column(default=None)
    pickup_code_version: Mapped[int] = mapped_column(
        SmallInteger(), default=0, server_default=text("0")
    )
    pickup_code_attempts: Mapped[int] = mapped_column(
        SmallInteger(), default=0, server_default=text("0")
    )
    proof_image_path: Mapped[str | None] = mapped_column(String(PROOF_PATH_LENGTH), default=None)
    delivered_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    cash_collected_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(LINE_TOTAL_PRECISION, PRICE_SCALE), default=None
    )
    cash_collected_at: Mapped[datetime | None] = mapped_column(default=None)
    courier_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    attempt_count: Mapped[int] = mapped_column(SmallInteger(), default=0, server_default=text("0"))
    courier_cancelled_at: Mapped[datetime | None] = mapped_column(default=None)
    courier_fee_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(LINE_TOTAL_PRECISION, PRICE_SCALE), default=None
    )
    cash_handover_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("delivery_cash_handovers.id", ondelete="SET NULL"), default=None
    )
    distance_km: Mapped[Decimal | None] = mapped_column(
        Numeric(DISTANCE_KM_PRECISION, DISTANCE_KM_SCALE), default=None
    )

    @property
    def is_partner_matched(self) -> bool:
        return (
            self.option == DeliveryOption.INSTANT
            and self.promoter_id is None
            and self.route_id is None
            and self.escalated_at is None
        )
