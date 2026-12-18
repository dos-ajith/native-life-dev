from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError
from app.core.messages import OrderMessages
from app.models.order import (
    ORDER_TRANSITIONS,
    DeliveryOption,
    Order,
    OrderStatus,
    PaymentMethod,
)
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.services.activity_log_service import ActivityLogService
from app.services.deal_availability import has_started
from app.services.deal_expiry_service import deal_clock_now
from app.services.earning_ledger import EarningLedger
from app.services.instant_delivery_search import InstantDeliverySearch
from app.services.order_payment_service import ensure_paid_if_online

ENTITY_TYPE = "order"
COURIER_DELIVERY_OPTIONS = frozenset({DeliveryOption.INSTANT, DeliveryOption.ROUTE})


class OrderFulfilment:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._activity_logs = ActivityLogService(db)
        self._earnings = EarningLedger(db)
        self._instant_search = InstantDeliverySearch(db)
        self._requests = DeliveryRequestRepository(db)

    def change_status(
        self, order: Order, target: OrderStatus, actor: User, via_delivery: bool = False
    ) -> Order:
        if target == OrderStatus.CANCELLED:
            raise BusinessRuleError(OrderMessages.USE_CANCEL)
        if target == OrderStatus.DELIVERED and order.is_collectable:
            raise BusinessRuleError(OrderMessages.DELIVERED_BY_COLLECTION_OTP)
        if (
            target == OrderStatus.DELIVERED
            and not via_delivery
            and order.delivery_option in COURIER_DELIVERY_OPTIONS
        ):
            raise BusinessRuleError(OrderMessages.DELIVERED_BY_COURIER)
        if target == OrderStatus.SHIPPED and not via_delivery and self._awaits_pickup_code(order):
            raise BusinessRuleError(OrderMessages.SHIPPED_BY_PICKUP_CODE)
        current = order.status
        if target not in ORDER_TRANSITIONS[current]:
            raise BusinessRuleError(
                OrderMessages.TRANSITION_INVALID.format(current=current.value, target=target.value)
            )
        if target == OrderStatus.CONFIRMED and self._is_before_deal_start(order):
            raise BusinessRuleError(OrderMessages.PRE_BOOKED)
        if target == OrderStatus.SHIPPED:
            ensure_paid_if_online(order)
        self._save_status(order, target, actor)
        if target == OrderStatus.CONFIRMED:
            self._instant_search.start_for_order(order, actor)
        return order

    def complete_collection(self, order: Order, actor: User, by_host: bool = False) -> Order:
        ensure_paid_if_online(order)
        order.cash_collected_by_host = (
            by_host and order.payment_method == PaymentMethod.CASH_ON_DELIVERY
        )
        self._save_status(order, OrderStatus.DELIVERED, actor)
        return order

    def _save_status(self, order: Order, target: OrderStatus, actor: User) -> None:
        current = order.status
        order.status = target
        self._db.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.ORDER_STATUS_CHANGED,
            entity_type=ENTITY_TYPE,
            entity_id=order.id,
            metadata={"from": current.value, "to": target.value},
        )
        self._earnings.sync_order(order.id, actor)

    @staticmethod
    def _is_before_deal_start(order: Order) -> bool:
        return order.deal is not None and not has_started(order.deal, deal_clock_now())

    def _awaits_pickup_code(self, order: Order) -> bool:
        if order.delivery_option != DeliveryOption.INSTANT:
            return False
        latest = self._requests.latest_for_order(order.id)
        return latest is not None and latest.is_partner_matched
