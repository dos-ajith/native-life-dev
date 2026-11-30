from uuid import UUID

from sqlalchemy.orm import Session

from app.models.deal import Deal
from app.models.order import Order
from app.repositories.deal_repository import DealRepository
from app.services.notification_service import NotificationService


def seller_of(deal: Deal) -> UUID:
    if deal.business is not None:
        return deal.business.owner_id
    return deal.created_by


class DealOrderNotifier:
    def __init__(self, db: Session) -> None:
        self._deals = DealRepository(db)
        self._notifications = NotificationService(db)

    def notify_placed(self, order: Order) -> None:
        if order.deal_id is None:
            return
        deal = self._deals.get_by_id(order.deal_id)
        if deal is None:
            return
        seller_id = seller_of(deal)
        if seller_id == order.customer_id:
            return
        self._notifications.notify_deal_order_placed(
            seller_id, order.customer_id, order.id, order.order_number, deal.name
        )
