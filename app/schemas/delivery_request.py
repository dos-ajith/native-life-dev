from datetime import date, datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator

from app.core.messages import DeliveryMessages
from app.models.delivery_request import DeliveryRequestStatus
from app.models.delivery_vehicle import VehicleType
from app.models.order import DeliveryOption, OrderStatus
from app.schemas.base import BaseReadSchema
from app.schemas.delivery_attempt import DeliveryAttemptRead
from app.schemas.delivery_route import GeoPoint
from app.schemas.post import Latitude, Longitude
from app.schemas.stop_state import StopState


class DeliveryRequestAccept(BaseModel):
    route_id: UUID | None = None


class DeliveryReRequest(BaseModel):
    route_id: UUID | None = None


class DeliveryRequestListQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: DeliveryRequestStatus = DeliveryRequestStatus.REQUESTED


class DeliveryStopsQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    delivery_date: date | None = None


class EligibleRouteRead(BaseModel):
    route_id: UUID
    route_name: str
    promoter_id: UUID
    promoter_name: str
    vehicle_type: VehicleType | None
    vehicle_name: str | None
    option: DeliveryOption
    fee: Decimal
    delivery_date: date


class NearbyRouteRead(EligibleRouteRead):
    start: GeoPoint
    end: GeoPoint
    path: list[GeoPoint] | None
    coverage_radius_m: int
    coverage: list[GeoPoint]


class NearMissRouteRead(EligibleRouteRead):
    meters_outside: int


class RiderLocationRead(BaseReadSchema):
    location: GeoPoint
    updated_at: datetime


class DeliveryRequestRead(BaseReadSchema):
    id: UUID
    order_id: UUID
    order_number: str
    option: DeliveryOption
    status: DeliveryRequestStatus
    delivery_date: date
    expires_at: datetime
    decided_at: datetime | None
    fee: Decimal
    route_id: UUID | None
    route_name: str | None
    route_start: GeoPoint | None = None
    route_end: GeoPoint | None = None
    promoter_id: UUID | None
    promoter_name: str | None
    delivery_partner_name: str | None = None
    customer_name: str
    shipping_address: str | None
    destination: GeoPoint | None
    open_for_claim: bool = False
    rider_location: RiderLocationRead | None = None
    picked_up_at: datetime | None = None
    returned_at: datetime | None = None
    started_at: datetime | None = None
    delivered_at: datetime | None = None
    handover_otp: str | None = None
    handover_otp_expires_at: datetime | None = None
    proof_available: bool = False
    attempt_count: int = 0
    attempts: list[DeliveryAttemptRead] = []


class DeliveryStopRead(BaseReadSchema):
    request_id: UUID
    request_status: DeliveryRequestStatus
    stop_state: StopState
    order_id: UUID
    order_number: str
    order_status: OrderStatus
    customer_name: str
    customer_phone: str | None
    representative_name: str | None
    representative_phone: str | None
    shipping_address: str | None
    destination: GeoPoint | None
    stop_number: int | None = None
    stop_count: int | None = None
    attempted_at: datetime | None = None
    rescheduled_to: date | None = None


class EligibleRouteListQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    option: DeliveryOption
    address_id: UUID
    deal_id: UUID | None = None


class InstantQuoteQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    address_id: UUID
    deal_id: UUID | None = None
    business_id: UUID | None = None

    @model_validator(mode="after")
    def _one_source(self) -> Self:
        if (self.deal_id is None) == (self.business_id is None):
            raise ValueError(DeliveryMessages.QUOTE_SOURCE_REQUIRED)
        return self


class InstantQuoteRead(BaseModel):
    distance_km: Decimal
    fee: Decimal


class NearbyRouteListQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    option: DeliveryOption
    latitude: Latitude
    longitude: Longitude


class NearMissRouteListQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    option: DeliveryOption
    address_id: UUID
