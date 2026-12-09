import enum
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.messages import LiveLocationMessages
from app.core.timezone import app_now, to_naive_app_time
from app.realtime.events import RealtimeEvent, RealtimeEventType
from app.realtime.publisher import RealtimePublisher, get_realtime_publisher
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.spatial import point_from_coordinates
from app.services.deal_expiry_service import deal_clock_now
from app.services.live_location_store import (
    LiveLocationStore,
    LivePoint,
    PointVerdict,
    Recipient,
    RouteAudience,
    get_live_location_store,
)
from app.services.partner_availability_service import PartnerAvailabilityService


class LocationErrorCode(enum.StrEnum):
    NOT_YOUR_ROUTE = "not_your_route"
    ROUTE_NOT_RUNNING = "route_not_running"
    TOO_FREQUENT = "too_frequent"
    STALE = "stale"
    INVALID = "invalid"
    UNAVAILABLE = "unavailable"


LOCATION_ERROR_STATUS = {
    LocationErrorCode.NOT_YOUR_ROUTE: 404,
    LocationErrorCode.ROUTE_NOT_RUNNING: 422,
    LocationErrorCode.TOO_FREQUENT: 429,
    LocationErrorCode.STALE: 422,
    LocationErrorCode.INVALID: 422,
    LocationErrorCode.UNAVAILABLE: 503,
}


class LocationRejectedError(AppError):
    def __init__(self, code: LocationErrorCode, message: str) -> None:
        super().__init__(message, errors=[{"code": code.value}])
        self.code = code
        self.status_code = LOCATION_ERROR_STATUS[code]


@dataclass(frozen=True)
class LocationReport:
    route_id: UUID
    latitude: float
    longitude: float
    accuracy_m: float | None
    recorded_at: datetime | None


def _position(route_id: UUID, point: LivePoint) -> dict[str, Any]:
    return {
        "route_id": str(route_id),
        "latitude": point.latitude,
        "longitude": point.longitude,
        "accuracy_m": point.accuracy_m,
        "updated_at": point.recorded_at.isoformat(),
    }


class DeliveryTrackingService:
    def __init__(
        self,
        db: Session,
        publisher: RealtimePublisher | None = None,
        store: LiveLocationStore | None = None,
        settings: Settings | None = None,
    ) -> None:
        self._db = db
        self._publisher = publisher or get_realtime_publisher()
        self._store = store or get_live_location_store()
        self._settings = settings or get_settings()
        self._routes = DeliveryRouteRepository(db)
        self._runs = DeliveryRouteRunRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)

    def record(self, report: LocationReport, actor_id: UUID) -> LivePoint:
        audience = self._audience(report.route_id, actor_id)
        if audience.courier_id != actor_id:
            raise LocationRejectedError(
                LocationErrorCode.NOT_YOUR_ROUTE, LiveLocationMessages.NOT_YOUR_ROUTE
            )
        point = self._point(report)
        offer = self._store.offer(report.route_id, point)
        if offer.verdict == PointVerdict.STALE:
            raise LocationRejectedError(LocationErrorCode.STALE, LiveLocationMessages.STALE)
        if offer.verdict == PointVerdict.TOO_FREQUENT:
            raise LocationRejectedError(
                LocationErrorCode.TOO_FREQUENT,
                LiveLocationMessages.TOO_FREQUENT.format(
                    seconds=self._settings.delivery_location_min_interval_seconds
                ),
            )
        self._broadcast(report.route_id, audience, point)
        if offer.write_due:
            self._write(report.route_id, actor_id, point)
        return point

    def _point(self, report: LocationReport) -> LivePoint:
        now = app_now()
        recorded_at = min(report.recorded_at or now, now)
        max_age = timedelta(seconds=self._settings.delivery_location_max_age_seconds)
        if now - recorded_at > max_age:
            raise LocationRejectedError(LocationErrorCode.STALE, LiveLocationMessages.STALE)
        return LivePoint(report.latitude, report.longitude, report.accuracy_m, recorded_at)

    def _audience(self, route_id: UUID, actor_id: UUID) -> RouteAudience:
        cached = self._store.audience(route_id)
        if cached is not None:
            return cached
        route = self._routes.get_by_id(route_id)
        if route is None:
            raise LocationRejectedError(
                LocationErrorCode.NOT_YOUR_ROUTE, LiveLocationMessages.NOT_YOUR_ROUTE
            )
        run = self._runs.running_for_route(route_id)
        if run is None or run.courier_id is None:
            if self._runs.assigned_to(route_id, actor_id) is None:
                raise LocationRejectedError(
                    LocationErrorCode.NOT_YOUR_ROUTE, LiveLocationMessages.NOT_YOUR_ROUTE
                )
            raise LocationRejectedError(
                LocationErrorCode.ROUTE_NOT_RUNNING, LiveLocationMessages.ROUTE_NOT_RUNNING
            )
        orders = [
            order
            for request in self._requests.list_accepted_stops(route_id, deal_clock_now().date())
            if (order := self._orders.get(request.order_id)) is not None
        ]
        recipients = tuple(
            Recipient(customer_id=user_id, order_id=order.id)
            for order in orders
            for user_id in (order.customer_id, order.representative_id)
            if user_id is not None
        )
        return self._store.remember_audience(route_id, run.courier_id, route.user_id, recipients)

    def _broadcast(self, route_id: UUID, audience: RouteAudience, point: LivePoint) -> None:
        position = _position(route_id, point)
        for recipient in audience.recipients:
            self._publisher.publish_to_user(
                recipient.customer_id,
                RealtimeEvent(
                    type=RealtimeEventType.DELIVERY_LOCATION_UPDATED,
                    data={"order_id": str(recipient.order_id), **position},
                ),
            )
        self._publisher.publish_to_user(
            audience.promoter_id,
            RealtimeEvent(
                type=RealtimeEventType.DELIVERY_LOCATION_UPDATED,
                data={"courier_id": str(audience.courier_id), **position},
            ),
        )

    def _write(self, route_id: UUID, courier_id: UUID, point: LivePoint) -> None:
        route = self._routes.get_by_id(route_id)
        if route is None:
            return
        route.current_location = point_from_coordinates(point.latitude, point.longitude)
        route.location_updated_at = to_naive_app_time(point.recorded_at)
        PartnerAvailabilityService(self._db).follow_run_location(
            courier_id, point.latitude, point.longitude
        )
        self._db.commit()
        self._store.mark_written(route_id)
