from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import OrderMessages, ParticipatingDealMessages
from app.models.order import Order, OrderStatus
from app.models.user import User
from app.repositories.deal_repository import DealRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.order import CollectionOtpConfirm, HostedOrderRead, PickupCodeConfirm
from app.schemas.pagination import PaginationParams
from app.services.deal_access_policy import is_participating_owner
from app.services.instant_pickup_service import InstantPickupService
from app.services.order_collection_service import OrderCollectionService


class HostedOrderService:
    def __init__(self, db: Session) -> None:
        self._deals = DealRepository(db)
        self._orders = OrderRepository(db)
        self._pickup = InstantPickupService(db)
        self._collection = OrderCollectionService(db)

    def list_orders(
        self, deal_id: UUID, status: OrderStatus | None, params: PaginationParams, owner: User
    ) -> tuple[list[HostedOrderRead], int]:
        self._ensure_hosts(deal_id, owner)
        orders, total = self._orders.list_for_deal(deal_id, status, params)
        return self._pickup.annotate([HostedOrderRead.from_order(order) for order in orders]), total

    def get(self, deal_id: UUID, order_id: UUID, owner: User) -> HostedOrderRead:
        return self._read(self._order_of(deal_id, order_id, owner))

    def confirm_pickup(
        self, deal_id: UUID, order_id: UUID, payload: PickupCodeConfirm, owner: User
    ) -> HostedOrderRead:
        order = self._order_of(deal_id, order_id, owner, for_update=True)
        self._pickup.confirm(order, payload.code, owner)
        self._collection.notify_handed_over(order, owner)
        return self._read(order)

    def collect(
        self, deal_id: UUID, order_id: UUID, payload: CollectionOtpConfirm, owner: User
    ) -> HostedOrderRead:
        order = self._order_of(deal_id, order_id, owner, for_update=True)
        return self._read(self._collection.collect(order, payload.code, owner, by_host=True))

    def _read(self, order: Order) -> HostedOrderRead:
        return self._pickup.annotate([HostedOrderRead.from_order(order)])[0]

    def _ensure_hosts(self, deal_id: UUID, owner: User) -> None:
        deal = self._deals.get_by_id(deal_id)
        if deal is None or not is_participating_owner(deal, owner):
            raise NotFoundError(ParticipatingDealMessages.NOT_FOUND)

    def _order_of(
        self, deal_id: UUID, order_id: UUID, owner: User, for_update: bool = False
    ) -> Order:
        self._ensure_hosts(deal_id, owner)
        order = self._orders.get_for_deal(order_id, deal_id, for_update)
        if order is None:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        return order
