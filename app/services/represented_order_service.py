from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import OrderMessages
from app.models.order import OrderStatus
from app.models.user import User
from app.repositories.order_repository import OrderRepository
from app.repositories.user_repository import UserRepository
from app.schemas.order import RepresentedOrderRead
from app.schemas.pagination import PaginationParams


class RepresentedOrderService:
    def __init__(self, db: Session) -> None:
        self._orders = OrderRepository(db)
        self._users = UserRepository(db)

    def list_mine(
        self, actor: User, status: OrderStatus | None, params: PaginationParams
    ) -> tuple[list[RepresentedOrderRead], int]:
        orders, total = self._orders.list_for_representative(actor.id, status, params)
        buyers = {
            user.id: user
            for user in self._users.get_by_ids_including_deleted(
                list({order.customer_id for order in orders})
            )
        }
        return [
            RepresentedOrderRead.from_order(order, buyers.get(order.customer_id))
            for order in orders
        ], total

    def get_mine(self, order_id: UUID, actor: User) -> RepresentedOrderRead:
        order = self._orders.get_for_representative(order_id, actor.id)
        if order is None:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        buyer = self._users.get_by_id_including_deleted(order.customer_id)
        return RepresentedOrderRead.from_order(order, buyer)
