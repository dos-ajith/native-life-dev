from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.messages import OrderMessages
from app.models.notification import NotificationType
from app.models.order import Order
from app.models.user import User, UserStatus
from app.repositories.user_block_repository import UserBlockRepository
from app.repositories.user_repository import UserRepository
from app.services.notification_service import NotificationService


class OrderRepresentativePolicy:
    def __init__(self, db: Session) -> None:
        self._users = UserRepository(db)
        self._blocks = UserBlockRepository(db)

    def resolve(self, representative_id: UUID | None, actor: User) -> UUID | None:
        if representative_id is None:
            return None
        if representative_id == actor.id:
            raise BusinessRuleError(OrderMessages.REPRESENTATIVE_IS_SELF)
        representative = self._users.get_by_id(representative_id)
        if (
            representative is None
            or representative.status != UserStatus.ACTIVE
            or self._blocks.exists_between(actor.id, representative.id)
        ):
            raise NotFoundError(OrderMessages.REPRESENTATIVE_NOT_FOUND)
        return representative.id


def notify_representative_named(notifications: NotificationService, order: Order) -> None:
    if order.representative_id is None:
        return
    notifications.notify_represented_order(
        order.representative_id,
        order.customer_id,
        NotificationType.ORDER_REPRESENTATIVE_NAMED,
        order.id,
        order.order_number,
    )


def representative_name(order: Order) -> str | None:
    person = order.representative
    return f"{person.first_name} {person.last_name}" if person is not None else None


def representative_phone(order: Order) -> str | None:
    return order.representative.phone if order.representative is not None else None
