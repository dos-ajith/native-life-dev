from uuid import UUID

from sqlalchemy.orm import Session

from app.models.notification import NotificationType
from app.models.order import Order
from app.models.user import User
from app.repositories.business_repository import BusinessRepository
from app.services.notification_service import NotificationService
from app.services.order_refunds import refund_after_return
from app.services.order_seller import host_id_of, seller_id_of


class ReturnedOrderNotifier:
    def __init__(self, db: Session) -> None:
        self._businesses = BusinessRepository(db)
        self._notifications = NotificationService(db)

    def notify_returning(self, order: Order) -> None:
        self._notify(order.customer_id, None, NotificationType.ORDER_RETURNING, order)

    def notify_back_at_pickup(self, order: Order) -> None:
        self._notify(order.customer_id, None, NotificationType.ORDER_BACK_AT_PICKUP, order)
        if order.representative_id is not None:
            self._notify(
                order.representative_id,
                None,
                NotificationType.REPRESENTED_ORDER_BACK_AT_PICKUP,
                order,
            )

    def notify_cancelled(self, order: Order, actor: User) -> None:
        refund = refund_after_return(order)
        if refund is not None:
            self._notify(
                order.customer_id,
                None,
                NotificationType.RETURNED_ORDER_REFUND_DUE,
                order,
                amount=refund,
            )
        others = [
            None if refund is not None else order.customer_id,
            order.representative_id,
            seller_id_of(order, self._businesses),
            host_id_of(order),
        ]
        for recipient_id in dict.fromkeys(others):
            if recipient_id is not None:
                self._notify(
                    recipient_id, actor.id, NotificationType.RETURNED_ORDER_CANCELLED, order
                )

    def _notify(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        order: Order,
        amount: str | None = None,
    ) -> None:
        self._notifications.notify_order(
            recipient_id, actor_id, type_, order.id, order.order_number, amount
        )
