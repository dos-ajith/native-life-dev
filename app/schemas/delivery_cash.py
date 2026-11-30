from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.base import BaseReadSchema


class CashCollectedQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    collected_on: date | None = None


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
    collected_on: date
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


class CashHandoverListQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    courier_id: UUID | None = None


class CashHandoverRead(BaseReadSchema):
    id: UUID
    promoter_id: UUID | None
    courier_id: UUID | None
    courier_name: str | None
    amount: Decimal
    currency: str
    collection_count: int
    received_at: datetime
