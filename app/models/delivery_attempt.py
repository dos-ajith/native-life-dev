import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.delivery_request import PROOF_PATH_LENGTH

ATTEMPT_NOTE_LENGTH = 500


class DeliveryFailureReason(enum.StrEnum):
    CUSTOMER_NOT_AVAILABLE = "customer_not_available"
    CUSTOMER_UNREACHABLE = "customer_unreachable"
    WRONG_ADDRESS = "wrong_address"
    CUSTOMER_REFUSED = "customer_refused"
    OTHER = "other"


class DeliveryAttempt(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "delivery_attempts"
    __table_args__ = (Index("ix_delivery_attempts_delivery_request_id", "delivery_request_id"),)

    delivery_request_id: Mapped[UUID] = mapped_column(
        ForeignKey("delivery_requests.id", ondelete="CASCADE")
    )
    courier_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    attempt_number: Mapped[int] = mapped_column(SmallInteger())
    reason: Mapped[DeliveryFailureReason] = mapped_column(
        Enum(
            DeliveryFailureReason,
            name="delivery_failure_reason",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        )
    )
    note: Mapped[str | None] = mapped_column(String(ATTEMPT_NOTE_LENGTH), default=None)
    proof_image_path: Mapped[str | None] = mapped_column(String(PROOF_PATH_LENGTH), default=None)
    attempted_at: Mapped[datetime]
