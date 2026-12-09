from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.messages import DeliveryRequestMessages, OrderMessages
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.notification import NotificationType
from app.models.order import DeliveryOption, Order, OrderStatus
from app.models.user import User
from app.repositories.business_repository import BusinessRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.order import OrderRead
from app.services.activity_log_service import ActivityLogService
from app.services.deal_order_notifier import seller_of
from app.services.earning_ledger import EarningLedger
from app.services.notification_service import NotificationService
from app.services.order_refunds import is_paid_online
from app.services.pickup_point import business_pickup

ENTITY_TYPE = "order"
UNSERVED_REQUEST_STATUSES = frozenset(
    {DeliveryRequestStatus.REJECTED, DeliveryRequestStatus.EXPIRED}
)
CHOICE_ORDER_STATUSES = frozenset({OrderStatus.PENDING, OrderStatus.CONFIRMED})


class DeliveryChoiceService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._orders = OrderRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._businesses = BusinessRepository(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)
        self._earnings = EarningLedger(db)

    def unserved_request(self, order: Order) -> DeliveryRequest | None:
        request = self._requests.latest_for_order(order.id)
        if (
            request is None
            or request.status not in UNSERVED_REQUEST_STATUSES
            or order.status not in CHOICE_ORDER_STATUSES
            or order.delivery_option == DeliveryOption.SELF_PICKUP
        ):
            return None
        return request

    def notify_cancelled(self, order: Order, request: DeliveryRequest) -> None:
        if not is_paid_online(order) or order.payment is None:
            return
        self._notifications.notify_delivery(
            order.customer_id,
            None,
            NotificationType.DELIVERY_CANCELLED_REFUND_DUE,
            request.id,
            order.order_number,
            amount=f"{order.payment.total_amount} {order.payment.currency}",
        )

    def switch_to_self_pickup(self, order_id: UUID, actor: User) -> OrderRead:
        owned = self._orders.get(order_id)
        if owned is None or owned.customer_id != actor.id:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        order = self._orders.get(order_id, for_update=True)
        if order is None:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        request = self.unserved_request(order)
        if request is None:
            self._db.rollback()
            raise BusinessRuleError(DeliveryRequestMessages.NOT_UNSERVED)
        if not self._self_pickup_offered(order):
            self._db.rollback()
            raise BusinessRuleError(DeliveryRequestMessages.SELF_PICKUP_UNAVAILABLE)
        refund_fee = order.delivery_fee if is_paid_online(order) else Decimal(0)
        self._apply(order)
        self._db.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_SELF_PICKUP_CHOSEN,
            entity_type=ENTITY_TYPE,
            entity_id=order.id,
            metadata={"order_number": order.order_number},
        )
        self._earnings.sync_order(order.id, actor)
        self._announce(order, request, refund_fee, actor)
        return OrderRead.from_order(order)

    def _apply(self, order: Order) -> None:
        order.total_amount = order.total_amount - order.delivery_fee
        order.delivery_fee = Decimal(0)
        order.delivery_option = DeliveryOption.SELF_PICKUP
        order.promoter_id = None
        order.expected_delivery_date = None
        order.expected_delivery_from = None
        order.expected_delivery_to = None
        order.shipping_address = None
        order.shipping_location = None
        order.shipping_village_id = None
        order.shipping_address_id = None

    def _self_pickup_offered(self, order: Order) -> bool:
        if order.deal is not None:
            return (
                DeliveryOption.SELF_PICKUP in order.deal.delivery_options
                and order.deal.pickup_location is not None
            )
        if order.business_id is None:
            return False
        business = self._businesses.get_by_id(order.business_id)
        return business is not None and business_pickup(business) is not None

    def _announce(
        self, order: Order, request: DeliveryRequest, refund_fee: Decimal, actor: User
    ) -> None:
        if refund_fee > 0:
            self._notifications.notify_delivery(
                order.customer_id,
                None,
                NotificationType.DELIVERY_FEE_REFUND_DUE,
                request.id,
                order.order_number,
                amount=f"{refund_fee} {order.currency}",
            )
        seller_id = self._seller_id(order)
        if seller_id is not None and seller_id != actor.id:
            self._notifications.notify_delivery(
                seller_id,
                actor.id,
                NotificationType.DELIVERY_SELF_PICKUP_CHOSEN,
                request.id,
                order.order_number,
            )

    def _seller_id(self, order: Order) -> UUID | None:
        if order.deal is not None:
            return seller_of(order.deal)
        business = (
            self._businesses.get_by_id(order.business_id) if order.business_id is not None else None
        )
        return business.owner_id if business is not None else None
