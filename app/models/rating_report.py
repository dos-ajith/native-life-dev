import enum
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.rating import MODERATION_REASON_LENGTH, Rating

if TYPE_CHECKING:
    from app.models.gis_village import GisVillage
    from app.models.user import User

REPORT_REASON_LENGTH = 500


class RatingReportOutcome(enum.StrEnum):
    UPHELD = "upheld"
    DISMISSED = "dismissed"


class RatingReport(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "rating_reports"

    rating_id: Mapped[UUID] = mapped_column(
        ForeignKey("ratings.id", ondelete="CASCADE"), unique=True
    )
    reporter_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    village_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("gis_villages.id", ondelete="RESTRICT"), default=None
    )
    reason: Mapped[str] = mapped_column(String(REPORT_REASON_LENGTH))
    outcome: Mapped[RatingReportOutcome | None] = mapped_column(
        Enum(
            RatingReportOutcome,
            name="rating_report_outcome",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=None,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(default=None)
    resolved_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    resolution_note: Mapped[str | None] = mapped_column(
        String(MODERATION_REASON_LENGTH), default=None
    )

    rating: Mapped[Rating] = relationship()
    village: Mapped["GisVillage | None"] = relationship()
    reporter: Mapped["User"] = relationship(foreign_keys=[reporter_id])
    resolved_by: Mapped["User | None"] = relationship(foreign_keys=[resolved_by_id])
