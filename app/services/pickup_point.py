from dataclasses import dataclass

from app.models.business import Business
from app.models.deal import Deal
from app.models.order import Order


@dataclass(frozen=True)
class PickupPoint:
    name: str
    address: str | None
    latitude: float
    longitude: float


def business_pickup(business: Business) -> PickupPoint | None:
    latitude, longitude = business.latitude, business.longitude
    if latitude is None or longitude is None:
        return None
    return PickupPoint(business.name, business.address_line, latitude, longitude)


def deal_pickup(deal: Deal) -> PickupPoint | None:
    latitude, longitude = deal.hub_latitude, deal.hub_longitude
    if latitude is not None and longitude is not None:
        host = deal.participating_business or deal.business
        name = host.name if host is not None else deal.name
        return PickupPoint(name, deal.hub_location, latitude, longitude)
    return business_pickup(deal.business) if deal.business is not None else None


def order_pickup(order: Order, business: Business | None) -> PickupPoint | None:
    if order.deal is not None:
        return deal_pickup(order.deal)
    return business_pickup(business) if business is not None else None
