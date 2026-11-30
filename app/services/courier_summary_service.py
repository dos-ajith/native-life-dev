from collections import Counter
from datetime import date
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import DeliveryRequestMessages
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.courier import (
    CourierCashSummaryRead,
    CourierNextStopRead,
    CourierRouteSummaryRead,
    CourierStopCountsRead,
    CourierSummaryRead,
    RouteState,
)
from app.schemas.delivery_route import GeoPoint
from app.schemas.delivery_vehicle import DeliveryVehicleRead
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_cash_service import DeliveryCashService
from app.services.stop_sequence import StopPosition, StopSequencer, is_finished, route_state

ROUTE_STATE_RANK = {
    RouteState.IN_PROGRESS: 0,
    RouteState.NOT_STARTED: 1,
    RouteState.COMPLETED: 2,
}


class CourierSummaryService:
    def __init__(self, db: Session) -> None:
        self._requests = DeliveryRequestRepository(db)
        self._routes = DeliveryRouteRepository(db)
        self._orders = OrderRepository(db)
        self._sequencer = StopSequencer(db)
        self._runs = DeliveryRouteRunRepository(db)
        self._cash = DeliveryCashService(db)

    def summary(self, actor: User, delivery_date: date | None) -> CourierSummaryRead:
        day = delivery_date or deal_clock_now().date()
        requests = self._requests.list_for_courier(actor.id, None, day)
        by_id = {request.id: request for request in requests}
        statuses = Counter(request.status for request in requests)
        cash = self._cash.for_courier(actor, day)
        assigned = self._routes.list_by_courier(actor.id)
        runs = self._runs.running_for_routes([route.id for route in assigned])
        routes = [
            summary
            for route in assigned
            if (summary := self._route_summary(route, day, by_id, runs.get(route.id))) is not None
        ]
        return CourierSummaryRead(
            delivery_date=day,
            counts=CourierStopCountsRead(
                to_deliver=statuses[DeliveryRequestStatus.ACCEPTED],
                delivered=statuses[DeliveryRequestStatus.DELIVERED],
                failed=statuses[DeliveryRequestStatus.FAILED],
                cancelled=statuses[DeliveryRequestStatus.CANCELLED],
            ),
            cash_collected=CourierCashSummaryRead(total=cash.total, count=cash.count),
            routes=sorted(routes, key=lambda item: (ROUTE_STATE_RANK[item.state], item.name)),
        )

    def _route_summary(
        self,
        route: DeliveryRoute,
        day: date,
        requests: dict[UUID, DeliveryRequest],
        run: DeliveryRouteRun | None,
    ) -> CourierRouteSummaryRead | None:
        stops = self._sequencer.positions(route.id, day)
        if not stops and run is None:
            return None
        delivered = sum(1 for stop in stops if stop.status == DeliveryRequestStatus.DELIVERED)
        failed = sum(1 for stop in stops if stop.status == DeliveryRequestStatus.FAILED)
        next_index = next(
            (index for index, stop in enumerate(stops) if not is_finished(stop)), None
        )
        return CourierRouteSummaryRead(
            route_id=route.id,
            name=route.name,
            vehicle=(
                DeliveryVehicleRead.model_validate(route.vehicle)
                if route.vehicle is not None
                else None
            ),
            state=route_state(stops, running=run is not None),
            run_started_at=run.started_at if run is not None else None,
            total_stops=len(stops),
            delivered=delivered,
            failed=failed,
            remaining=len(stops) - delivered - failed,
            next_stop=(
                self._next_stop(stops[next_index], next_index + 1, requests)
                if next_index is not None
                else None
            ),
        )

    def _next_stop(
        self, stop: StopPosition, number: int, requests: dict[UUID, DeliveryRequest]
    ) -> CourierNextStopRead:
        request = requests.get(stop.request_id) or self._requests.get(stop.request_id)
        if request is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        order = self._orders.get(request.order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        has_destination = (
            order.shipping_latitude is not None and order.shipping_longitude is not None
        )
        return CourierNextStopRead(
            request_id=request.id,
            stop_number=number,
            order_number=order.order_number,
            option=request.option,
            customer_name=order.customer_name,
            shipping_address=order.shipping_address,
            destination=(
                GeoPoint(latitude=order.shipping_latitude, longitude=order.shipping_longitude)
                if has_destination
                else None
            ),
        )
