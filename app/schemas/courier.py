import enum
from datetime import date, datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, model_validator

from app.core.messages import DeliveryTeamMessages
from app.models.delivery_request import DeliveryRequestStatus
from app.models.order import DeliveryOption, PaymentMethod
from app.schemas.base import BaseReadSchema
from app.schemas.date_range import DateRange
from app.schemas.delivery_attempt import DeliveryAttemptRead
from app.schemas.delivery_route import DeliveryRouteRead, GeoPoint
from app.schemas.delivery_vehicle import DeliveryVehicleRead


class CourierPromoterRead(BaseModel):
    id: UUID
    name: str
    phone: str | None


class CourierProfileRead(BaseModel):
    id: UUID
    first_name: str
    last_name: str
    email: str | None
    phone: str | None
    promoter: CourierPromoterRead | None
    vehicle: DeliveryVehicleRead | None
    courier_pay_per_delivery: Decimal | None


class CourierDateFilter(BaseModel):
    model_config = ConfigDict(frozen=True)

    delivery_date: date | None = None
    date_from: date | None = None
    date_to: date | None = None

    @model_validator(mode="after")
    def _consistent_dates(self) -> Self:
        if self.delivery_date and (self.date_from or self.date_to):
            raise ValueError(DeliveryTeamMessages.DATE_FILTERS_CONFLICT)
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError(DeliveryTeamMessages.DATE_RANGE_INVALID)
        return self

    def period(self) -> DateRange:
        if self.delivery_date is not None:
            return DateRange(self.delivery_date, self.delivery_date)
        return DateRange(self.date_from, self.date_to)


class CourierRequestListQuery(CourierDateFilter):
    status: DeliveryRequestStatus | None = None


class CourierRequestRead(BaseReadSchema):
    id: UUID
    order_id: UUID
    order_number: str
    option: DeliveryOption
    status: DeliveryRequestStatus
    delivery_date: date
    route_id: UUID | None
    route_name: str | None
    customer_name: str
    customer_phone: str | None
    representative_name: str | None
    representative_phone: str | None
    shipping_address: str | None
    destination: GeoPoint | None
    started_at: datetime | None
    delivered_at: datetime | None
    proof_available: bool
    payment_method: PaymentMethod
    amount_to_collect: Decimal
    currency: str
    cash_collected_amount: Decimal | None
    attempt_count: int
    attempts: list[DeliveryAttemptRead]
    stop_number: int | None
    stop_count: int | None
    pickup_name: str | None = None
    pickup_address: str | None = None
    pickup: GeoPoint | None = None
    pickup_code: str | None = None
    picked_up_at: datetime | None = None
    return_pending: bool = False
    returned_at: datetime | None = None


class CourierOfferRead(BaseReadSchema):
    request_id: UUID
    order_number: str
    pickup_name: str
    pickup_address: str | None
    pickup: GeoPoint
    shipping_address: str | None
    destination: GeoPoint
    distance_km: Decimal
    delivery_fee: Decimal
    payment_method: PaymentMethod
    amount_to_collect: Decimal
    currency: str
    offered_at: datetime
    expires_at: datetime


class RouteState(enum.StrEnum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class CourierSummaryQuery(CourierDateFilter):
    pass


class CourierNextStopRead(BaseModel):
    request_id: UUID
    stop_number: int
    order_number: str
    option: DeliveryOption
    customer_name: str
    shipping_address: str | None
    destination: GeoPoint | None


class CourierRouteSummaryRead(BaseReadSchema):
    route_id: UUID
    name: str
    vehicle: DeliveryVehicleRead | None
    state: RouteState
    run_started_at: datetime | None
    total_stops: int
    delivered: int
    failed: int
    attempted: int
    remaining: int
    next_stop: CourierNextStopRead | None


class CourierStopCountsRead(BaseModel):
    to_deliver: int
    delivered: int
    failed: int
    attempted: int
    cancelled: int


class CourierCashSummaryRead(BaseModel):
    total: Decimal
    count: int


class CourierSummaryRead(BaseModel):
    delivery_date: date
    date_from: date | None
    date_to: date | None
    counts: CourierStopCountsRead
    cash_collected: CourierCashSummaryRead
    routes: list[CourierRouteSummaryRead]


class RouteRunRead(BaseReadSchema):
    id: UUID
    route_id: UUID
    run_date: date
    started_at: datetime
    finished_at: datetime | None
    vehicle: DeliveryVehicleRead | None


class CourierRouteRead(DeliveryRouteRead):
    active_run: RouteRunRead | None
