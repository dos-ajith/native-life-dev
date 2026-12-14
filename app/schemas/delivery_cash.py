from datetime import date, datetime
from decimal import Decimal
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.core.messages import DeliveryRequestMessages
from app.schemas.base import BaseReadSchema
from app.schemas.date_range import DateRange
from app.schemas.route_run_admin import OverrideReason


class CashCollectedQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    collected_on: date | None = None
    date_from: date | None = None
    date_to: date | None = None

    @model_validator(mode="after")
    def _consistent_dates(self) -> Self:
        if self.collected_on and (self.date_from or self.date_to):
            raise ValueError(DeliveryRequestMessages.CASH_DATE_FILTERS_CONFLICT)
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError(DeliveryRequestMessages.CASH_DATE_RANGE_INVALID)
        return self

    def period(self) -> DateRange:
        if self.collected_on is not None:
            return DateRange(self.collected_on, self.collected_on)
        return DateRange(self.date_from, self.date_to)


class CashCollectionRead(BaseReadSchema):
    request_id: UUID
    order_id: UUID
    order_number: str
    customer_name: str
    amount: Decimal
    currency: str
    collected_at: datetime
    courier_id: UUID | None
    courier_name: str | None
    handover_id: UUID | None


class CourierCashTotalRead(BaseModel):
    courier_id: UUID | None
    courier_name: str | None
    total: Decimal
    count: int


class CashCollectedRead(BaseModel):
    collected_on: date | None
    date_from: date | None
    date_to: date | None
    total: Decimal
    count: int
    couriers: list[CourierCashTotalRead]
    collections: list[CashCollectionRead]


class CashInHandRead(BaseModel):
    total: Decimal
    count: int
    couriers: list[CourierCashTotalRead]
    collections: list[CashCollectionRead]


class CashHandoverCreate(BaseModel):
    courier_id: UUID
    amount: Decimal = Field(gt=0)


class CashHandoverDateQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    date_from: date | None = None
    date_to: date | None = None

    @model_validator(mode="after")
    def _ordered_dates(self) -> Self:
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError(DeliveryRequestMessages.CASH_DATE_RANGE_INVALID)
        return self

    def period(self) -> DateRange:
        return DateRange(self.date_from, self.date_to)


class CashHandoverListQuery(CashHandoverDateQuery):
    courier_id: UUID | None = None


class AdminCashHandoverCreate(CashHandoverCreate):
    promoter_id: UUID
    reason: OverrideReason


class CashInHandPairRead(BaseModel):
    promoter_id: UUID
    promoter_name: str | None
    courier_id: UUID
    courier_name: str | None
    total: Decimal
    currency: str
    count: int


class CashHandoverRead(BaseReadSchema):
    id: UUID
    promoter_id: UUID | None
    courier_id: UUID | None
    courier_name: str | None
    amount: Decimal
    currency: str
    collection_count: int
    received_at: datetime
    recorded_by_id: UUID | None = None
    record_reason: str | None = None
