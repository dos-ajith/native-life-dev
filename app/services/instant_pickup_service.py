from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.messages import DeliveryRequestMessages
from app.core.timezone import naive_app_now
from app.models.delivery_request import DeliveryRequest
from app.models.notification import NotificationType
from app.models.order import DeliveryOption, Order, OrderStatus
from app.models.user import User
from app.repositories.business_repository import BusinessRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.order import OrderHandoverRead
from app.services.activity_log_service import ActivityLogService
from app.services.notification_service import NotificationService
from app.services.order_fulfilment import OrderFulfilment
from app.services.order_seller import host_id_of, seller_id_of
from app.services.partner_pay import PartnerPay
from app.services.pickup_code import (
    PICKUP_CODE_MAX_ATTEMPTS,
    parcel_is_awaiting_return,
    pickup_code_is_visible,
    pickup_code_matches,
)
from app.services.returned_order_notifier import ReturnedOrderNotifier

ENTITY_TYPE = "delivery_request"


class InstantPickupService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._businesses = BusinessRepository(db)
        self._fulfilment = OrderFulfilment(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)
        self._partner_pay = PartnerPay(db)
        self._returned_orders = ReturnedOrderNotifier(db)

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
        if request.courier_id is not None:
            self._notifications.notify_delivery(
                request.courier_id,
                actor.id,
                NotificationType.DELIVERY_PICKUP_CONFIRMED,
                request.id,
                order.order_number,
            )
        return order

    def annotate[Read: OrderHandoverRead](self, reads: list[Read]) -> list[Read]:
        candidates = [
            read.id
            for read in reads
            if read.delivery_option == DeliveryOption.INSTANT
            and read.status == OrderStatus.CONFIRMED
        ]
        if not candidates:
            return reads
        waiting = {
            request.order_id: request for request in self._requests.list_awaiting_pickup(candidates)
        }
        return [self._with_progress(read, waiting.get(read.id)) for read in reads]

    def _with_progress[Read: OrderHandoverRead](
        self, read: Read, request: DeliveryRequest | None
    ) -> Read:
        if request is None:
            return read
        attempts_left = max(PICKUP_CODE_MAX_ATTEMPTS - request.pickup_code_attempts, 0)
        return read.model_copy(
            update={
                "pickup_awaiting": True,
                "pickup_locked": attempts_left == 0,
                "pickup_attempts_left": attempts_left,
            }
        )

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

    def mark_returned(self, request_id: UUID, actor: User) -> None:
        if self._requests.get_for_courier(request_id, actor.id) is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        request = self._requests.get(request_id, for_update=True)
        if request is None or not parcel_is_awaiting_return(request):
            self._db.rollback()
            raise BusinessRuleError(DeliveryRequestMessages.RETURN_NOT_PENDING)
        order = self._order_of(request, for_update=True)
        request.returned_at = naive_app_now()
        if order.status == OrderStatus.SHIPPED:
            order.returned_at = request.returned_at
        earning = self._partner_pay.stage_instant(request, order)
        self._db.commit()
        self._log(request, order, actor, ActivityAction.DELIVERY_PARCEL_RETURNED)
        self._partner_pay.log(earning, actor)
        for recipient_id in (seller_id_of(order, self._businesses), host_id_of(order)):
            if recipient_id is not None:
                self._notifications.notify_delivery(
                    recipient_id,
                    actor.id,
                    NotificationType.DELIVERY_PARCEL_RETURNED,
                    request.id,
                    order.order_number,
                )
        if order.is_back_at_pickup:
            self._returned_orders.notify_back_at_pickup(order)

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

    def _order_of(self, request: DeliveryRequest, for_update: bool = False) -> Order:
        order = self._orders.get(request.order_id, for_update)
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
