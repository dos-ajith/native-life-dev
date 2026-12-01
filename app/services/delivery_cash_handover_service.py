from decimal import Decimal

from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.messages import DeliveryRequestMessages
from app.models.delivery_cash_handover import DeliveryCashHandover
from app.models.user import User
from app.repositories.delivery_cash_handover_repository import DeliveryCashHandoverRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.user_repository import UserRepository
from app.schemas.date_range import DateRange
from app.schemas.delivery_cash import (
    CashHandoverCreate,
    CashHandoverListQuery,
    CashHandoverRead,
)
from app.schemas.pagination import PaginationParams
from app.services.activity_log_service import ActivityLogService
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_cash_service import courier_name
from app.services.notification_service import NotificationService

ENTITY_TYPE = "delivery_cash_handover"
ZERO = Decimal(0)


def _received_within(period: DateRange) -> list[ColumnElement[bool]]:
    start, end = period.bounds()
    filters: list[ColumnElement[bool]] = []
    if start is not None:
        filters.append(DeliveryCashHandover.received_at >= start)
    if end is not None:
        filters.append(DeliveryCashHandover.received_at < end)
    return filters


class DeliveryCashHandoverService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._handovers = DeliveryCashHandoverRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._users = UserRepository(db)
        self._activity_logs = ActivityLogService(db)
        self._notifications = NotificationService(db)

    def receive(self, payload: CashHandoverCreate, actor: User) -> CashHandoverRead:
        requests = self._requests.lock_cash_in_hand(actor.id, payload.courier_id)
        if not requests:
            raise BusinessRuleError(DeliveryRequestMessages.NO_CASH_IN_HAND)
        total = sum((request.cash_collected_amount or ZERO for request in requests), ZERO)
        if total != payload.amount:
            raise BusinessRuleError(DeliveryRequestMessages.CASH_AMOUNT_CHANGED)
        order = self._orders.get(requests[0].order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        handover = self._handovers.add(
            DeliveryCashHandover(
                promoter_id=actor.id,
                courier_id=payload.courier_id,
                amount=total,
                currency=order.currency,
                collection_count=len(requests),
                received_at=deal_clock_now(),
            )
        )
        for request in requests:
            request.cash_handover_id = handover.id
        self._db.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_CASH_RECEIVED,
            entity_type=ENTITY_TYPE,
            entity_id=handover.id,
            metadata={
                "courier_id": str(payload.courier_id),
                "amount": str(total),
                "collection_count": len(requests),
            },
        )
        self._notifications.notify_cash_received(
            payload.courier_id,
            actor.id,
            handover.id,
            f"{total} {handover.currency}",
            len(requests),
        )
        return self._read(handover)

    def list_for_promoter(
        self, actor: User, query: CashHandoverListQuery, params: PaginationParams
    ) -> tuple[list[CashHandoverRead], int]:
        filters: list[ColumnElement[bool]] = [DeliveryCashHandover.promoter_id == actor.id]
        if query.courier_id is not None:
            filters.append(DeliveryCashHandover.courier_id == query.courier_id)
        return self._page([*filters, *_received_within(query.period())], params)

    def list_for_courier(
        self, actor: User, period: DateRange, params: PaginationParams
    ) -> tuple[list[CashHandoverRead], int]:
        filters = [DeliveryCashHandover.courier_id == actor.id, *_received_within(period)]
        return self._page(filters, params)

    def _page(
        self, filters: list[ColumnElement[bool]], params: PaginationParams
    ) -> tuple[list[CashHandoverRead], int]:
        rows, total = self._handovers.page(filters, params)
        return [self._read(row) for row in rows], total

    def _read(self, handover: DeliveryCashHandover) -> CashHandoverRead:
        courier = (
            self._users.get_by_id_including_deleted(handover.courier_id)
            if handover.courier_id is not None
            else None
        )
        return CashHandoverRead(
            id=handover.id,
            promoter_id=handover.promoter_id,
            courier_id=handover.courier_id,
            courier_name=courier_name(courier),
            amount=handover.amount,
            currency=handover.currency,
            collection_count=handover.collection_count,
            received_at=handover.received_at,
        )
