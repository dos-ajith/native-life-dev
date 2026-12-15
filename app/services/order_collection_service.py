from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError
from app.core.messages import OrderMessages
from app.models.notification import NotificationType
from app.models.order import Order
from app.models.user import User
from app.repositories.business_repository import BusinessRepository
from app.services.activity_log_service import ActivityLogService
from app.services.collection_otp import COLLECTION_OTP_MAX_ATTEMPTS, collection_otp_matches
from app.services.notification_service import NotificationService
from app.services.order_fulfilment import OrderFulfilment
from app.services.order_seller import seller_id_of

ENTITY_TYPE = "order"


class OrderCollectionService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._businesses = BusinessRepository(db)
        self._fulfilment = OrderFulfilment(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def collect(self, order: Order, code: str, actor: User, by_host: bool = False) -> Order:
        self._ensure_collectable(order)
        if order.collection_otp_attempts >= COLLECTION_OTP_MAX_ATTEMPTS:
            self._db.rollback()
            raise BusinessRuleError(OrderMessages.COLLECTION_OTP_LOCKED)
        if not collection_otp_matches(order, code):
            order.collection_otp_attempts += 1
            self._db.commit()
            raise BusinessRuleError(OrderMessages.COLLECTION_OTP_INVALID)
        order.collection_otp_attempts = 0
        try:
            self._fulfilment.complete_collection(order, actor, by_host)
        except Exception:
            self._db.rollback()
            raise
        self._notifications.notify_order(
            order.customer_id,
            None,
            NotificationType.ORDER_COLLECTED,
            order.id,
            order.order_number,
        )
        self.notify_handed_over(order, actor)
        return order

    def notify_handed_over(self, order: Order, actor: User) -> None:
        seller_id = seller_id_of(order, self._businesses)
        if seller_id is None:
            return
        self._notifications.notify_order(
            seller_id,
            actor.id,
            NotificationType.ORDER_HANDED_OVER,
            order.id,
            order.order_number,
        )

    def renew_otp(self, order: Order, actor: User) -> Order:
        self._ensure_collectable(order)
        if order.handover_recipient_id != actor.id:
            self._db.rollback()
            raise BusinessRuleError(OrderMessages.COLLECTION_OTP_WITH_REPRESENTATIVE)
        order.collection_otp_version += 1
        order.collection_otp_attempts = 0
        self._db.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.ORDER_COLLECTION_OTP_RENEWED,
            entity_type=ENTITY_TYPE,
            entity_id=order.id,
            metadata={"order_number": order.order_number},
        )
        return order

    def _ensure_collectable(self, order: Order) -> None:
        if not order.is_collectable:
            self._db.rollback()
            raise BusinessRuleError(OrderMessages.NOT_COLLECTABLE)
