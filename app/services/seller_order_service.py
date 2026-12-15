from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import OrderMessages
from app.models.order import BUSINESS_CANCELLABLE_STATUSES, Order, OrderStatus
from app.models.user import User
from app.plugins.registry import PluginRegistry
from app.repositories.order_repository import OrderRepository
from app.schemas.order import (
    CollectionOtpConfirm,
    OrderCancel,
    OrderRead,
    OrderStatusCountsRead,
    OrderStatusUpdate,
    PickupCodeConfirm,
    SellerOrderFilter,
    SellerOrderListQuery,
)
from app.schemas.pagination import PaginationParams
from app.services.instant_pickup_service import InstantPickupService
from app.services.order_cancellation import OrderCancellation
from app.services.order_collection_service import OrderCollectionService
from app.services.order_fulfilment import OrderFulfilment


class SellerOrderService:
    def __init__(self, db: Session, registry: PluginRegistry | None = None) -> None:
        self._orders = OrderRepository(db)
        self._cancellation = OrderCancellation(db, registry)
        self._fulfilment = OrderFulfilment(db)
        self._pickup = InstantPickupService(db)
        self._collection = OrderCollectionService(db)

    def list_orders(
        self, query: SellerOrderListQuery, params: PaginationParams, actor: User
    ) -> tuple[list[OrderRead], int]:
        orders, total = self._orders.list_for_individual_seller(
            actor.id, query.status, query.deal_id, query.search, params
        )
        reads = [OrderRead.from_order(order) for order in orders]
        return self._pickup.annotate(reads), total

    def count_orders(self, query: SellerOrderFilter, actor: User) -> OrderStatusCountsRead:
        counts = self._orders.count_by_status_for_individual_seller(
            actor.id, query.deal_id, query.search
        )
        by_status = {status: counts.get(status, 0) for status in OrderStatus}
        return OrderStatusCountsRead(total=sum(by_status.values()), by_status=by_status)

    def get(self, order_id: UUID, actor: User) -> OrderRead:
        return self._pickup.annotate([OrderRead.from_order(self._order_of(order_id, actor))])[0]

    def update_status(self, order_id: UUID, payload: OrderStatusUpdate, actor: User) -> OrderRead:
        order = self._order_of(order_id, actor, for_update=True)
        return OrderRead.from_order(self._fulfilment.change_status(order, payload.status, actor))

    def confirm_pickup(self, order_id: UUID, payload: PickupCodeConfirm, actor: User) -> OrderRead:
        order = self._order_of(order_id, actor, for_update=True)
        return OrderRead.from_order(self._pickup.confirm(order, payload.code, actor))

    def collect(self, order_id: UUID, payload: CollectionOtpConfirm, actor: User) -> OrderRead:
        order = self._order_of(order_id, actor, for_update=True)
        return OrderRead.from_order(self._collection.collect(order, payload.code, actor))

    def cancel(self, order_id: UUID, payload: OrderCancel, actor: User) -> OrderRead:
        order = self._order_of(order_id, actor, for_update=True)
        cancelled = self._cancellation.cancel(
            order, actor, payload.reason, BUSINESS_CANCELLABLE_STATUSES
        )
        return OrderRead.from_order(cancelled)

    def _order_of(self, order_id: UUID, actor: User, for_update: bool = False) -> Order:
        order = self._orders.get_sold_by_individual(order_id, actor.id, for_update)
        if order is None:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        return order
