from datetime import datetime
from uuid import UUID

from app.models.partner_availability import PartnerAvailability
from app.schemas.base import BaseReadSchema
from app.schemas.delivery_route import GeoPoint
from app.schemas.delivery_vehicle import DeliveryVehicleRead


class GoOnline(GeoPoint):
    vehicle_id: UUID


class PartnerAvailabilityRead(BaseReadSchema):
    is_online: bool
    auto_offline_minutes: int
    suspension_reason: str | None = None
    vehicle: DeliveryVehicleRead | None = None
    latitude: float | None = None
    longitude: float | None = None
    location_updated_at: datetime | None = None
    online_since: datetime | None = None

    @classmethod
    def of(cls, row: PartnerAvailability, auto_offline_minutes: int) -> "PartnerAvailabilityRead":
        return cls(
            is_online=True,
            auto_offline_minutes=auto_offline_minutes,
            vehicle=(
                DeliveryVehicleRead.model_validate(row.vehicle) if row.vehicle is not None else None
            ),
            latitude=row.latitude,
            longitude=row.longitude,
            location_updated_at=row.location_updated_at,
            online_since=row.online_since,
        )
