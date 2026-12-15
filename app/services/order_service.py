from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import OrderMessages
from app.models.delivery_request import DeliveryRequestStatus
from app.models.order import CUSTOMER_CANCELLABLE_STATUSES, Order, OrderStatus
from app.models.user import User
from app.plugins.registry import PluginRegistry
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.order import OrderCancel, OrderRead
from app.schemas.pagination import PaginationParams
from app.services.collection_otp import collection_otp_for
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_choice_service import CHOICE_ORDER_STATUSES, DeliveryChoiceService
from app.services.handover_otp import handover_otp, otp_expires_at, otp_is_active
from app.services.order_cancellation import OrderCancellation
from app.services.order_collection_service import OrderCollectionService


class OrderService:
    def __init__(self, db: Session, registry: PluginRegistry | None = None) -> None:
        self._orders = OrderRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._cancellation = OrderCancellation(db, registry)
        self._choices = DeliveryChoiceService(db)
        self._collection = OrderCollectionService(db)

    def list_mine(
        self, actor: User, status: OrderStatus | None, params: PaginationParams
    ) -> tuple[list[OrderRead], int]:
        orders, total = self._orders.list_for_customer(actor.id, status, params)
        return [OrderRead.from_order(order) for order in orders], total

    def get_mine(self, order_id: UUID, actor: User) -> OrderRead:
        order = self._own_order(order_id, actor)
        return self._with_handover_otp(self._with_collection_otp(order, actor), order)

    def renew_collection_otp(self, order_id: UUID, actor: User) -> OrderRead:
        order = self._own_locked_order(order_id, actor)
        return self._with_collection_otp(self._collection.renew_otp(order, actor), actor)

    def _with_collection_otp(self, order: Order, actor: User) -> OrderRead:
        return OrderRead.from_order(order).model_copy(
            update={"collection_otp": collection_otp_for(order, actor.id)}
        )

    def _with_handover_otp(self, read: OrderRead, order: Order) -> OrderRead:
        if order.status != OrderStatus.SHIPPED or order.representative_id is not None:
            return read
        request = self._requests.latest_for_order(order.id)
        if (
            request is None
            or request.status != DeliveryRequestStatus.ACCEPTED
            or not otp_is_active(request, deal_clock_now())
        ):
            return read
        return read.model_copy(
            update={
                "handover_otp": handover_otp(request.id, request.handover_otp_version),
                "handover_otp_expires_at": otp_expires_at(request),
            }
        )

    def cancel_mine(self, order_id: UUID, payload: OrderCancel, actor: User) -> OrderRead:
        order = self._own_locked_order(order_id, actor)
        unserved = self._choices.unserved_request(order)
        statuses = CUSTOMER_CANCELLABLE_STATUSES if unserved is None else CHOICE_ORDER_STATUSES
        cancelled = self._cancellation.cancel(order, actor, payload.reason, statuses)
        if unserved is not None:
            self._choices.notify_cancelled(cancelled, unserved)
        return OrderRead.from_order(cancelled)

    def _own_locked_order(self, order_id: UUID, actor: User) -> Order:
        self._own_order(order_id, actor)
        order = self._orders.get(order_id, for_update=True)
        if order is None:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        return order

    def _own_order(self, order_id: UUID, actor: User) -> Order:
        order = self._orders.get(order_id)
        if order is None or order.customer_id != actor.id:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        return order
