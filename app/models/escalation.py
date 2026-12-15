import enum
from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.offer import OfferKind, offer_kind_type

if TYPE_CHECKING:
    from app.models.gis_village import GisVillage
    from app.models.user import User


class EscalationResolution(enum.StrEnum):
    ACCEPTED = "accepted"
    CLOSED = "closed"


class Escalation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "escalations"

    kind: Mapped[OfferKind] = mapped_column(offer_kind_type)
    subject_id: Mapped[UUID]
    village_id: Mapped[UUID] = mapped_column(ForeignKey("gis_villages.id", ondelete="RESTRICT"))
    resolution: Mapped[EscalationResolution | None] = mapped_column(
        Enum(
            EscalationResolution,
            name="escalation_resolution",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        default=None,
    )
    resolved_at: Mapped[datetime | None] = mapped_column(default=None)
    resolved_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    resolution_note: Mapped[str | None] = mapped_column(Text(), default=None)

    village: Mapped["GisVillage"] = relationship()
    resolved_by: Mapped["User | None"] = relationship()
