from typing import Any
from uuid import UUID

from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

LABEL_LENGTH = 100


class PromoterLocation(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "promoter_locations"
    __table_args__ = (UniqueConstraint("user_id", name="uq_promoter_locations_user_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    label: Mapped[str | None] = mapped_column(String(LABEL_LENGTH), default=None)
    location: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False)
    )

    @property
    def latitude(self) -> float:
        return float(to_shape(self.location).y)

    @property
    def longitude(self) -> float:
        return float(to_shape(self.location).x)
