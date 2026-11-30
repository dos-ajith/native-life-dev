from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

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
