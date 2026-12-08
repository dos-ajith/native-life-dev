from datetime import datetime
from typing import Any
from uuid import UUID

from geoalchemy2 import Geometry
from geoalchemy2.shape import to_shape
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.delivery_vehicle import DeliveryVehicle


class PartnerAvailability(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "partner_availabilities"
    __table_args__ = (UniqueConstraint("user_id", name="uq_partner_availabilities_user_id"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    vehicle_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("delivery_vehicles.id", ondelete="SET NULL")
    )
    is_online: Mapped[bool] = mapped_column()
    location: Mapped[Any] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326, spatial_index=False)
    )
    location_updated_at: Mapped[datetime] = mapped_column()
    online_since: Mapped[datetime] = mapped_column()

    vehicle: Mapped[DeliveryVehicle | None] = relationship()

    @property
    def latitude(self) -> float:
        return float(to_shape(self.location).y)

    @property
    def longitude(self) -> float:
        return float(to_shape(self.location).x)
