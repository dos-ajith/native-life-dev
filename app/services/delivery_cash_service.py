from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import DeliveryRequestMessages
from app.models.delivery_request import DeliveryRequest
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.user_repository import UserRepository
from app.schemas.delivery_cash import (
    CashCollectedRead,
    CashCollectionRead,
    CashInHandRead,
    CourierCashTotalRead,
)
from app.services.deal_expiry_service import deal_clock_now

ZERO = Decimal(0)


@dataclass(frozen=True)
class CashTally:
    total: Decimal
    count: int
    couriers: list[CourierCashTotalRead]
    collections: list[CashCollectionRead]


def _day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min)
    return start, start + timedelta(days=1)


def courier_name(user: User | None) -> str | None:
    return f"{user.first_name} {user.last_name}" if user is not None else None


class DeliveryCashService:
    def __init__(self, db: Session) -> None:
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._users = UserRepository(db)

    def for_courier(self, actor: User, day: date | None) -> CashCollectedRead:
        target = day or deal_clock_now().date()
        start, end = _day_bounds(target)
        tally = self._tally(self._requests.list_cash_collected_by_courier(actor.id, start, end))
        return CashCollectedRead(collected_on=target, **vars(tally))

    def for_promoter(self, actor: User, day: date | None) -> CashCollectedRead:
        target = day or deal_clock_now().date()
        start, end = _day_bounds(target)
        tally = self._tally(self._requests.list_cash_collected_for_promoter(actor.id, start, end))
        return CashCollectedRead(collected_on=target, **vars(tally))

    def in_hand_of_courier(self, actor: User) -> CashInHandRead:
        tally = self._tally(self._requests.list_cash_in_hand_of_courier(actor.id))
        return CashInHandRead(**vars(tally))

    def in_hand_for_promoter(self, actor: User) -> CashInHandRead:
        tally = self._tally(self._requests.list_cash_in_hand_for_promoter(actor.id))
        return CashInHandRead(**vars(tally))

    def _tally(self, requests: list[DeliveryRequest]) -> CashTally:
        names: dict[UUID, str | None] = {}
        collections = [self._collection(request, names) for request in requests]
        totals: dict[UUID | None, CourierCashTotalRead] = {}
        for item in collections:
            current = totals.get(item.courier_id)
            totals[item.courier_id] = CourierCashTotalRead(
                courier_id=item.courier_id,
                courier_name=item.courier_name,
                total=(current.total if current else ZERO) + item.amount,
                count=(current.count if current else 0) + 1,
            )
        return CashTally(
            total=sum((item.amount for item in collections), ZERO),
            count=len(collections),
            couriers=list(totals.values()),
            collections=collections,
        )

    def _collection(
        self, request: DeliveryRequest, names: dict[UUID, str | None]
    ) -> CashCollectionRead:
        order = self._orders.get(request.order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        courier_id = request.delivered_by_id
        if courier_id is not None and courier_id not in names:
            names[courier_id] = courier_name(self._users.get_by_id_including_deleted(courier_id))
        return CashCollectionRead(
            request_id=request.id,
            order_id=request.order_id,
            order_number=order.order_number,
            customer_name=order.customer_name,
            amount=request.cash_collected_amount or ZERO,
            currency=order.currency,
            collected_at=request.cash_collected_at or request.updated_at,
            courier_id=courier_id,
            courier_name=names.get(courier_id) if courier_id is not None else None,
            handover_id=request.cash_handover_id,
        )
