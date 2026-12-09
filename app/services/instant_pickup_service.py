from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.messages import DeliveryRequestMessages
from app.core.timezone import naive_app_now
from app.models.delivery_request import DeliveryRequest
from app.models.notification import NotificationType
from app.models.order import Order, OrderStatus
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository
from app.services.activity_log_service import ActivityLogService
from app.services.notification_service import NotificationService
from app.services.order_fulfilment import OrderFulfilment
from app.services.pickup_code import (
    PICKUP_CODE_MAX_ATTEMPTS,
    pickup_code_is_visible,
    pickup_code_matches,
)

ENTITY_TYPE = "delivery_request"


class InstantPickupService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._fulfilment = OrderFulfilment(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def confirm(self, order: Order, code: str, actor: User) -> Order:
        request = self._awaiting_request(order)
        if request.pickup_code_attempts >= PICKUP_CODE_MAX_ATTEMPTS:
            self._db.rollback()
            raise BusinessRuleError(DeliveryRequestMessages.PICKUP_CODE_LOCKED)
        if not pickup_code_matches(request, code):
            request.pickup_code_attempts += 1
            self._db.commit()
            raise BusinessRuleError(DeliveryRequestMessages.PICKUP_CODE_INVALID)
        request.picked_up_at = naive_app_now()
        request.pickup_code_attempts = 0
        try:
            self._fulfilment.change_status(order, OrderStatus.SHIPPED, actor, via_delivery=True)
        except Exception:
            self._db.rollback()
            raise
        self._log(request, order, actor, ActivityAction.DELIVERY_PICKUP_CONFIRMED)
        self._notifications.notify_delivery(
            order.customer_id,
            request.courier_id,
            NotificationType.DELIVERY_PICKED_UP,
            request.id,
            order.order_number,
        )
        return order

    def renew(self, request_id: UUID, actor: User) -> None:
        if self._requests.get_for_courier(request_id, actor.id) is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        request = self._requests.get(request_id, for_update=True)
        if request is None or not pickup_code_is_visible(request):
            self._db.rollback()
            raise BusinessRuleError(DeliveryRequestMessages.PICKUP_NOT_AWAITING)
        order = self._order_of(request)
        request.pickup_code_version += 1
        request.pickup_code_attempts = 0
        self._db.commit()
        self._log(request, order, actor, ActivityAction.DELIVERY_PICKUP_CODE_RENEWED)

    def _awaiting_request(self, order: Order) -> DeliveryRequest:
        latest = self._requests.latest_for_order(order.id)
        request = self._requests.get(latest.id, for_update=True) if latest is not None else None
        if (
            request is None
            or not pickup_code_is_visible(request)
            or order.status != OrderStatus.CONFIRMED
        ):
            self._db.rollback()
            raise BusinessRuleError(DeliveryRequestMessages.PICKUP_NOT_AWAITING)
        return request

    def _order_of(self, request: DeliveryRequest) -> Order:
        order = self._orders.get(request.order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        return order

    def _log(self, request: DeliveryRequest, order: Order, actor: User, action: str) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=request.id,
            metadata={"order_id": str(order.id)},
        )
