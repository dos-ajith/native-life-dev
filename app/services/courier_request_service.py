from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import DeliveryRequestMessages
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.order import DeliveryOption, Order, PaymentMethod
from app.models.user import User
from app.repositories.delivery_attempt_repository import DeliveryAttemptRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.courier import CourierRequestRead
from app.schemas.date_range import DateRange
from app.schemas.delivery_attempt import DeliveryAttemptRead
from app.schemas.delivery_route import GeoPoint
from app.services.instant_delivery_search import InstantDeliverySearch
from app.services.order_representative import representative_name, representative_phone
from app.services.pickup_code import (
    parcel_is_awaiting_return,
    pickup_code,
    pickup_code_is_visible,
)
from app.services.stop_sequence import UNNUMBERED_LAST, StopNumber, StopSequencer

ZERO = Decimal(0)


def amount_to_collect(order: Order, request: DeliveryRequest) -> Decimal:
    if order.payment_method != PaymentMethod.CASH_ON_DELIVERY:
        return ZERO
    if request.status != DeliveryRequestStatus.ACCEPTED:
        return ZERO
    return order.total_amount


def _listing_key(read: CourierRequestRead) -> tuple[date, str, str, int]:
    return (
        read.delivery_date,
        read.route_name or "",
        str(read.route_id or ""),
        read.stop_number if read.stop_number is not None else UNNUMBERED_LAST,
    )


class CourierRequestService:
    def __init__(self, db: Session) -> None:
        self._requests = DeliveryRequestRepository(db)
        self._routes = DeliveryRouteRepository(db)
        self._orders = OrderRepository(db)
        self._attempts = DeliveryAttemptRepository(db)
        self._sequencer = StopSequencer(db)
        self._search = InstantDeliverySearch(db)

    def list_for(
        self, actor: User, status: DeliveryRequestStatus | None, period: DateRange
    ) -> list[CourierRequestRead]:
        requests = self._requests.list_for_courier(
            actor.id, status, period.date_from, period.date_to
        )
        numbers = self._sequencer.numbers_for(requests)
        reads = [self._read(request, numbers.get(request.id)) for request in requests]
        return sorted(reads, key=_listing_key)

    def get_for(self, request_id: UUID, actor: User) -> CourierRequestRead:
        request = self._requests.get_for_courier(request_id, actor.id)
        if request is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        return self._read(request, self._sequencer.numbers_for([request]).get(request.id))

    def _read(self, request: DeliveryRequest, stop: StopNumber | None = None) -> CourierRequestRead:
        order = self._orders.get(request.order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        route = self._routes.get_by_id(request.route_id) if request.route_id else None
        has_destination = (
            order.shipping_latitude is not None and order.shipping_longitude is not None
        )
        pickup = (
            self._search.pickup_for(order) if request.option == DeliveryOption.INSTANT else None
        )
        return CourierRequestRead(
            id=request.id,
            order_id=order.id,
            order_number=order.order_number,
            option=request.option,
            status=request.status,
            delivery_date=request.delivery_date,
            route_id=request.route_id,
            route_name=route.name if route is not None else None,
            customer_name=order.customer_name,
            customer_phone=order.customer_phone,
            representative_name=representative_name(order),
            representative_phone=representative_phone(order),
            shipping_address=order.shipping_address,
            destination=(
                GeoPoint(latitude=order.shipping_latitude, longitude=order.shipping_longitude)
                if has_destination
                else None
            ),
            started_at=request.started_at,
            delivered_at=request.delivered_at,
            proof_available=request.proof_image_path is not None,
            payment_method=order.payment_method,
            amount_to_collect=amount_to_collect(order, request),
            currency=order.currency,
            cash_collected_amount=request.cash_collected_amount,
            distance_km=request.distance_km,
            attempt_count=request.attempt_count,
            attempts=[
                DeliveryAttemptRead.of(attempt)
                for attempt in self._attempts.list_for_request(request.id)
            ],
            stop_number=stop.number if stop is not None else None,
            stop_count=stop.count if stop is not None else None,
            pickup_name=pickup.name if pickup else None,
            pickup_address=pickup.address if pickup else None,
            pickup=(
                GeoPoint(latitude=pickup.latitude, longitude=pickup.longitude) if pickup else None
            ),
            pickup_code=(
                pickup_code(request.id, request.pickup_code_version)
                if pickup_code_is_visible(request)
                else None
            ),
            picked_up_at=request.picked_up_at,
            return_pending=parcel_is_awaiting_return(request),
            returned_at=request.returned_at,
        )
