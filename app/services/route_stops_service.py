from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import DeliveryRequestMessages, DeliveryRouteMessages
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.order import Order
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.delivery_request import DeliveryStopRead
from app.schemas.delivery_route import GeoPoint
from app.schemas.stop_state import StopState
from app.services.deal_expiry_service import deal_clock_now
from app.services.order_representative import representative_name, representative_phone
from app.services.stop_sequence import StopNumber, StopPosition, StopSequencer, stop_state


class RouteStopsService:
    def __init__(self, db: Session) -> None:
        self._routes = DeliveryRouteRepository(db)
        self._runs = DeliveryRouteRunRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._sequencer = StopSequencer(db)

    def for_promoter(
        self, route_id: UUID, delivery_date: date | None, actor: User
    ) -> list[DeliveryStopRead]:
        route = self._routes.get_by_id(route_id)
        if route is None or route.user_id != actor.id:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        day = delivery_date or deal_clock_now().date()
        pending = [
            request
            for request in self._requests.list_stops(route_id, day)
            if request.status == DeliveryRequestStatus.REQUESTED
        ]
        return self._day_stops(route_id, day) + [
            self._read(request, StopState.PENDING) for request in pending
        ]

    def for_courier(
        self, route_id: UUID, delivery_date: date | None, actor: User
    ) -> list[DeliveryStopRead]:
        route = self._routes.get_by_id(route_id)
        if route is None or self._runs.assigned_to(route_id, actor.id) is None:
            raise NotFoundError(DeliveryRouteMessages.NOT_FOUND)
        return self._day_stops(route_id, delivery_date or deal_clock_now().date())

    def _day_stops(self, route_id: UUID, day: date) -> list[DeliveryStopRead]:
        rows = self._sequencer.stop_rows(route_id, day)
        count = len(rows)
        return [
            self._read(
                request,
                stop_state(position),
                StopNumber(number=index, count=count),
                position,
            )
            for index, (request, position) in enumerate(rows, start=1)
        ]

    def _read(
        self,
        request: DeliveryRequest,
        state: StopState,
        number: StopNumber | None = None,
        position: StopPosition | None = None,
    ) -> DeliveryStopRead:
        order = self._order_of(request)
        attempted_at = position.attempted_at if position is not None else None
        return DeliveryStopRead(
            request_id=request.id,
            request_status=request.status,
            stop_state=state,
            order_id=order.id,
            order_number=order.order_number,
            order_status=order.status,
            customer_name=order.customer_name,
            customer_phone=order.customer_phone,
            representative_name=representative_name(order),
            representative_phone=representative_phone(order),
            shipping_address=order.shipping_address,
            destination=_destination(order),
            stop_number=number.number if number is not None else None,
            stop_count=number.count if number is not None else None,
            attempted_at=attempted_at,
            rescheduled_to=request.delivery_date if attempted_at is not None else None,
        )

    def _order_of(self, request: DeliveryRequest) -> Order:
        order = self._orders.get(request.order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        return order


def _destination(order: Order) -> GeoPoint | None:
    if order.shipping_latitude is None or order.shipping_longitude is None:
        return None
    return GeoPoint(latitude=order.shipping_latitude, longitude=order.shipping_longitude)
