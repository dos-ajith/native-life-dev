from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User

SUSPENSION_REASON_LENGTH = 500


class DeliveryPartnerSuspension(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "delivery_partner_suspensions"
    __table_args__ = (
        Index("ix_delivery_partner_suspensions_user_id", "user_id"),
        Index(
            "uq_delivery_partner_suspensions_active",
            "user_id",
            unique=True,
            postgresql_where=text("reactivated_at IS NULL"),
        ),
    )

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    reason: Mapped[str] = mapped_column(String(SUSPENSION_REASON_LENGTH))
    suspended_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    reactivated_at: Mapped[datetime | None] = mapped_column(default=None)
    reactivated_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    reactivation_reason: Mapped[str | None] = mapped_column(
        String(SUSPENSION_REASON_LENGTH), default=None
    )

    suspended_by: Mapped["User | None"] = relationship(foreign_keys=[suspended_by_id])
    reactivated_by: Mapped["User | None"] = relationship(foreign_keys=[reactivated_by_id])
