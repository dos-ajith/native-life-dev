from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User

DEAL_HOLD_REASON_MAX_LENGTH = 500
DEAL_HOLD_ROLE_MAX_LENGTH = 100


class DealHold(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "deal_holds"
    __table_args__ = (Index("ix_deal_holds_deal_id", "deal_id"),)

    deal_id: Mapped[UUID] = mapped_column(ForeignKey("deals.id", ondelete="CASCADE"))
    held_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    held_by_role: Mapped[str] = mapped_column(String(DEAL_HOLD_ROLE_MAX_LENGTH))
    reason: Mapped[str] = mapped_column(String(DEAL_HOLD_REASON_MAX_LENGTH))
    released_by: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    released_at: Mapped[datetime | None] = mapped_column(default=None)

    holder: Mapped["User | None"] = relationship(foreign_keys=[held_by], lazy="joined")
    releaser: Mapped["User | None"] = relationship(foreign_keys=[released_by], lazy="joined")
