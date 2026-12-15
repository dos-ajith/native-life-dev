from uuid import UUID

from app.models.order import Order
from app.repositories.business_repository import BusinessRepository
from app.services.deal_order_notifier import seller_of


def seller_id_of(order: Order, businesses: BusinessRepository) -> UUID | None:
    if order.deal is not None:
        return seller_of(order.deal)
    business = businesses.get_by_id(order.business_id) if order.business_id is not None else None
    return business.owner_id if business is not None else None


def host_id_of(order: Order) -> UUID | None:
    host = order.deal.participating_business if order.deal is not None else None
    return host.owner_id if host is not None else None
