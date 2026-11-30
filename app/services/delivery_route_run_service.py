from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import DeliveryRouteMessages, DeliveryRouteRunMessages
from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.services.activity_log_service import ActivityLogService
from app.services.deal_expiry_service import deal_clock_now
from app.services.live_location_store import LiveLocationStore, get_live_location_store

ENTITY_TYPE = "delivery_route_run"


def require_running(runs: DeliveryRouteRunRepository, route_id: UUID | None) -> DeliveryRouteRun:
    run = runs.running_for_route(route_id) if route_id is not None else None
    if run is None:
        raise BusinessRuleError(DeliveryRouteRunMessages.START_ROUTE_FIRST)
    return run


class DeliveryRouteRunService:
    def __init__(self, db: Session, store: LiveLocationStore | None = None) -> None:
        self._db = db
        self._routes = DeliveryRouteRepository(db)
        self._runs = DeliveryRouteRunRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._store = store or get_live_location_store()
        self._activity_logs = ActivityLogService(db)

    def start(self, route_id: UUID, actor: User) -> DeliveryRouteRun:
        route = self._assigned_route(route_id, actor)
        if route.vehicle is None:
            raise BusinessRuleError(DeliveryRouteRunMessages.VEHICLE_REQUIRED)
        if not route.vehicle.is_active:
            raise BusinessRuleError(DeliveryRouteRunMessages.VEHICLE_INACTIVE)
        if self._runs.running_for_route(route.id) is not None:
            raise ConflictError(DeliveryRouteRunMessages.ALREADY_RUNNING)
        if self._runs.running_for_courier(actor.id) is not None:
            raise ConflictError(DeliveryRouteRunMessages.ANOTHER_RUNNING)
        now = deal_clock_now()
        if not self._requests.list_accepted_stops(route.id, now.date()):
            raise BusinessRuleError(DeliveryRouteRunMessages.NO_OPEN_STOPS)
        try:
            run = self._runs.add(
                DeliveryRouteRun(
                    route_id=route.id,
                    courier_id=actor.id,
                    vehicle_id=route.vehicle_id,
                    run_date=now.date(),
                    started_at=now,
                )
            )
            self._db.commit()
        except IntegrityError:
            self._db.rollback()
            raise ConflictError(DeliveryRouteRunMessages.ANOTHER_RUNNING) from None
        self._log(actor, ActivityAction.DELIVERY_ROUTE_RUN_STARTED, run)
        return run

    def finish(self, route_id: UUID, actor: User) -> DeliveryRouteRun:
        route = self._assigned_route(route_id, actor)
        run = self._runs.running_for_route(route.id, for_update=True)
        if run is None:
            raise BusinessRuleError(DeliveryRouteRunMessages.NOT_RUNNING)
        now = deal_clock_now()
        if self._requests.list_accepted_stops(route.id, now.date()):
            raise BusinessRuleError(DeliveryRouteRunMessages.OPEN_STOPS_LEFT)
        run.finished_at = now
        route.current_location = None
        route.location_updated_at = None
        self._db.commit()
        self._store.forget(route.id)
        self._log(actor, ActivityAction.DELIVERY_ROUTE_RUN_FINISHED, run)
        return run

    def running_for(self, route_id: UUID) -> DeliveryRouteRun | None:
        return self._runs.running_for_route(route_id)

    def _assigned_route(self, route_id: UUID, actor: User) -> DeliveryRoute:
        route = self._routes.get_by_id(route_id)
        if route is None or route.courier_id != actor.id:
            raise NotFoundError(DeliveryRouteMessages.NOT_FOUND)
        return route

    def _log(self, actor: User, action: str, run: DeliveryRouteRun) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=run.id,
            metadata={"route_id": str(run.route_id), "run_date": run.run_date.isoformat()},
        )
