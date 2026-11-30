from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError, NotFoundError
from app.core.messages import DeliveryRouteMessages, DeliveryRouteRunMessages
from app.models.delivery_route import DeliveryRoute
from app.models.notification import NotificationType
from app.models.user import User
from app.models.user_native_place import NativePlaceSlot
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.spatial import line_from_coordinates, point_from_coordinates
from app.repositories.user_native_place_repository import UserNativePlaceRepository
from app.schemas.delivery_route import DeliveryRouteCreate, DeliveryRouteUpdate, GeoPoint
from app.services.activity_log_service import ActivityLogService
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_vehicle_service import DeliveryVehicleService
from app.services.notification_service import NotificationService
from app.services.promoter_team_scope import PromoterTeamScope

ENTITY_TYPE = "delivery_route"
POINT_FIELDS = ("start_point", "end_point")
LABEL_FIELDS = ("start_label", "end_label")


def _point(coordinates: GeoPoint) -> Any:
    return point_from_coordinates(coordinates.latitude, coordinates.longitude)


def _touches_running_fields(route: DeliveryRoute, changes: dict[str, Any]) -> bool:
    return (
        ("courier_id" in changes and changes["courier_id"] != route.courier_id)
        or ("vehicle_id" in changes and changes["vehicle_id"] != route.vehicle_id)
        or changes.get("is_active") is False
    )


def _line(path: list[GeoPoint] | None) -> Any:
    if path is None:
        return None
    return line_from_coordinates([(point.latitude, point.longitude) for point in path])


class DeliveryRouteService:
    def __init__(self, db: Session) -> None:
        self._routes = DeliveryRouteRepository(db)
        self._native_places = UserNativePlaceRepository(db)
        self._vehicles = DeliveryVehicleService(db)
        self._team = PromoterTeamScope(db)
        self._runs = DeliveryRouteRunRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_for(self, actor: User) -> list[DeliveryRoute]:
        return self._routes.list_by_user(actor.id)

    def get_owned(self, route_id: UUID, actor: User) -> DeliveryRoute:
        route = self._routes.get_by_id(route_id)
        if route is None or route.user_id != actor.id:
            raise NotFoundError(DeliveryRouteMessages.NOT_FOUND)
        return route

    def create(self, payload: DeliveryRouteCreate, actor: User) -> DeliveryRoute:
        if payload.courier_id is not None:
            self._team.team_member(actor.id, payload.courier_id)
        if payload.vehicle_id is not None:
            self._vehicles.ensure_selectable(payload.vehicle_id, actor)
            if payload.courier_id is not None:
                self._vehicles.ensure_belongs_to_courier(payload.vehicle_id, payload.courier_id)
        self._ensure_unique(
            actor,
            payload.name,
            (payload.start_point.latitude, payload.start_point.longitude),
            (payload.end_point.latitude, payload.end_point.longitude),
            None,
        )
        route = self._routes.add(
            DeliveryRoute(
                user_id=actor.id,
                village_id=self._native_village_id(actor),
                vehicle_id=payload.vehicle_id,
                courier_id=payload.courier_id,
                name=payload.name,
                start_label=payload.start_label,
                end_label=payload.end_label,
                start_point=_point(payload.start_point),
                end_point=_point(payload.end_point),
                path=_line(payload.path),
                coverage_radius_m=payload.coverage_radius_m,
                is_active=payload.is_active,
            )
        )
        route_id = route.id
        self._routes.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_ROUTE_CREATED,
            entity_type=ENTITY_TYPE,
            entity_id=route_id,
        )
        if payload.courier_id is not None:
            self._alert_assigned(route_id, route.name, payload.courier_id, 0, actor)
        return self.get_owned(route_id, actor)

    def update(self, route_id: UUID, payload: DeliveryRouteUpdate, actor: User) -> DeliveryRoute:
        route = self.get_owned(route_id, actor)
        changes = payload.model_dump(exclude_unset=True)
        if _touches_running_fields(route, changes) and self._runs.running_for_route(route.id):
            raise ConflictError(DeliveryRouteRunMessages.LOCKED_WHILE_RUNNING)
        courier_id = changes.get("courier_id", route.courier_id)
        vehicle_id = changes.get("vehicle_id", route.vehicle_id)
        courier_changed = courier_id is not None and courier_id != route.courier_id
        vehicle_changed = vehicle_id is not None and vehicle_id != route.vehicle_id
        if courier_id is not None and courier_changed:
            self._team.team_member(actor.id, courier_id)
        if vehicle_id is not None and vehicle_changed:
            self._vehicles.ensure_selectable(vehicle_id, actor)
        if (
            courier_id is not None
            and vehicle_id is not None
            and (courier_changed or vehicle_changed)
        ):
            self._vehicles.ensure_belongs_to_courier(vehicle_id, courier_id)
        start = payload.start_point or GeoPoint(
            latitude=route.start_latitude, longitude=route.start_longitude
        )
        end = payload.end_point or GeoPoint(
            latitude=route.end_latitude, longitude=route.end_longitude
        )
        self._ensure_unique(
            actor,
            changes.get("name") or route.name,
            (start.latitude, start.longitude),
            (end.latitude, end.longitude),
            route.id,
        )
        for field in ("name", "coverage_radius_m", "is_active"):
            if changes.get(field) is not None:
                setattr(route, field, changes[field])
        if "vehicle_id" in changes:
            route.vehicle_id = changes["vehicle_id"]
        previous_courier_id = route.courier_id
        moved_stops = 0
        if "courier_id" in changes and changes["courier_id"] != previous_courier_id:
            route.courier_id = changes["courier_id"]
            moved_stops = self._move_open_stops(route.id, route.courier_id)
        for field in LABEL_FIELDS:
            if field in changes:
                setattr(route, field, changes[field])
        for field in POINT_FIELDS:
            if changes.get(field) is not None:
                setattr(route, field, _point(getattr(payload, field)))
        if changes.get("path") is not None:
            route.path = _line(payload.path)
        elif any(changes.get(field) is not None for field in POINT_FIELDS):
            route.path = None
        self._routes.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_ROUTE_UPDATED,
            entity_type=ENTITY_TYPE,
            entity_id=route_id,
            metadata={"updated_fields": list(changes.keys())},
        )
        if route.courier_id != previous_courier_id:
            self._alert_courier_change(route, previous_courier_id, moved_stops, actor)
        return self.get_owned(route_id, actor)

    def _move_open_stops(self, route_id: UUID, courier_id: UUID | None) -> int:
        stops = self._requests.list_open_on_route_from(route_id, deal_clock_now().date())
        for stop in stops:
            stop.courier_id = courier_id
        return len(stops)

    def _alert_courier_change(
        self,
        route: DeliveryRoute,
        previous_courier_id: UUID | None,
        moved_stops: int,
        actor: User,
    ) -> None:
        if previous_courier_id is not None:
            self._notifications.notify_route_courier_change(
                previous_courier_id,
                actor.id,
                NotificationType.DELIVERY_ROUTE_UNASSIGNED,
                route.id,
                route.name,
            )
        if route.courier_id is not None:
            self._alert_assigned(route.id, route.name, route.courier_id, moved_stops, actor)

    def _alert_assigned(
        self, route_id: UUID, route_name: str, courier_id: UUID, stop_count: int, actor: User
    ) -> None:
        self._notifications.notify_route_courier_change(
            courier_id,
            actor.id,
            NotificationType.DELIVERY_ROUTE_ASSIGNED,
            route_id,
            route_name,
            stop_count,
        )

    def delete(self, route_id: UUID, actor: User) -> None:
        route = self.get_owned(route_id, actor)
        if self._runs.running_for_route(route.id):
            raise ConflictError(DeliveryRouteRunMessages.LOCKED_WHILE_RUNNING)
        open_deliveries = self._requests.count_open_on_route(route.id)
        if open_deliveries:
            raise ConflictError(
                DeliveryRouteMessages.HAS_OPEN_DELIVERIES.format(count=open_deliveries)
            )
        self._routes.delete(route)
        self._routes.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_ROUTE_DELETED,
            entity_type=ENTITY_TYPE,
            entity_id=route_id,
        )

    def _ensure_unique(
        self,
        actor: User,
        name: str,
        start: tuple[float, float],
        end: tuple[float, float],
        exclude_id: UUID | None,
    ) -> None:
        if self._routes.name_taken(actor.id, name, exclude_id):
            raise ConflictError(DeliveryRouteMessages.NAME_TAKEN)
        if self._routes.path_taken(actor.id, start, end, exclude_id):
            raise ConflictError(DeliveryRouteMessages.PATH_TAKEN)

    def _native_village_id(self, actor: User) -> UUID:
        primary = self._native_places.get_by_slot(actor.id, NativePlaceSlot.PRIMARY)
        if primary is None:
            raise NotFoundError(DeliveryRouteMessages.NO_NATIVE_PLACE)
        return primary.village_id
