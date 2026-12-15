from datetime import datetime, time
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.offer import OfferKind
from app.models.order import DeliveryOption, Order, OrderStatus
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.offer_repository import OfferRepository
from app.repositories.order_repository import OrderRepository
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_request_service import DeliveryRequestService
from app.services.instant_delivery_search import InstantDeliverySearch

KIND = OfferKind.INSTANT_DELIVERY


def _start_of_today() -> datetime:
    return datetime.combine(deal_clock_now().date(), time.min)


class InstantDeliveryRetry:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._offers = OfferRepository(db)
        self._search = InstantDeliverySearch(db)
        self._deliveries = DeliveryRequestService(db)

    def offer_waiting_to(self, partner: User) -> int:
        restarted = 0
        for waiting in self._requests.list_waiting_for_partner(_start_of_today()):
            order = self._orders.get(waiting.order_id)
            if order is None or not self._is_new_to(waiting, order, partner):
                continue
            if self.restart(waiting, None):
                restarted += 1
        return restarted

    def restart(
        self, waiting: DeliveryRequest, actor: User | None, picked_id: UUID | None = None
    ) -> bool:
        order = self._orders.get(waiting.order_id, for_update=True)
        latest = self._requests.latest_for_order(waiting.order_id)
        if (
            order is None
            or order.status != OrderStatus.CONFIRMED
            or order.delivery_option != DeliveryOption.INSTANT
            or latest is None
            or latest.id != waiting.id
            or latest.status != DeliveryRequestStatus.EXPIRED
        ):
            self._db.rollback()
            return False
        self._deliveries.search_again(order, waiting, actor, picked_id)
        return True

    def _is_new_to(self, waiting: DeliveryRequest, order: Order, partner: User) -> bool:
        if self._offers.was_offered(KIND, waiting.id, partner.id):
            return False
        return self._search.can_offer_to(order, partner.id)
