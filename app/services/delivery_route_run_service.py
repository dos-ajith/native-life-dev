from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import DeliveryRouteMessages, DeliveryRouteRunMessages
from app.models.delivery_request import DeliveryRequest
from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun, RouteRunStatus
from app.models.earning import Earning
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.services.activity_log_service import ActivityLogService
from app.services.deal_expiry_service import deal_clock_now
from app.services.distance import rounded_km
from app.services.live_location_store import LiveLocationStore, get_live_location_store
from app.services.partner_pay import PartnerPay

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
        self._partner_pay = PartnerPay(db)

    def start(self, route_id: UUID, actor: User) -> DeliveryRouteRun:
        route = self._route(route_id)
        run = self._runs.assigned_to(route.id, actor.id)
        if run is None:
            raise NotFoundError(DeliveryRouteMessages.NOT_FOUND)
        if run.status == RouteRunStatus.RUNNING:
            raise ConflictError(DeliveryRouteRunMessages.ALREADY_RUNNING)
        now = deal_clock_now()
        if run.run_date != now.date():
            raise BusinessRuleError(DeliveryRouteRunMessages.NOT_RUN_DATE)
        if run.vehicle is None or not run.vehicle.is_active:
            raise BusinessRuleError(DeliveryRouteRunMessages.VEHICLE_INACTIVE)
        if not self._requests.list_accepted_stops(route.id, now.date()):
            raise BusinessRuleError(DeliveryRouteRunMessages.NO_OPEN_STOPS)
        run.status = RouteRunStatus.RUNNING
        run.started_at = now
        run.distance_km = rounded_km(self._routes.length_km(route.id))
        self._db.commit()
        self._log(actor, ActivityAction.DELIVERY_ROUTE_RUN_STARTED, run)
        return run

    def finish(self, route_id: UUID, actor: User) -> DeliveryRouteRun:
        route = self._route(route_id)
        if self._runs.assigned_to(route.id, actor.id) is None:
            raise NotFoundError(DeliveryRouteMessages.NOT_FOUND)
        run = self._runs.running_for_route(route.id, for_update=True)
        if run is None:
            raise BusinessRuleError(DeliveryRouteRunMessages.NOT_RUNNING)
        self.ensure_no_open_stops(run)
        if self.unreceived_cash(run):
            raise BusinessRuleError(DeliveryRouteRunMessages.CASH_NOT_HANDED_OVER)
        earning = self.close(run, route)
        self._log(actor, ActivityAction.DELIVERY_ROUTE_RUN_FINISHED, run)
        self.log_pay(earning, actor)
        return run

    def ensure_no_open_stops(self, run: DeliveryRouteRun) -> None:
        if self._requests.list_accepted_stops(run.route_id, run.run_date):
            raise BusinessRuleError(DeliveryRouteRunMessages.OPEN_STOPS_LEFT)

    def unreceived_cash(self, run: DeliveryRouteRun) -> list[DeliveryRequest]:
        if run.courier_id is None:
            return []
        return self._requests.run_cash_in_hand(run.route_id, run.run_date, run.courier_id)

    def close(self, run: DeliveryRouteRun, route: DeliveryRoute) -> Earning | None:
        run.status = RouteRunStatus.FINISHED
        run.finished_at = deal_clock_now()
        route.current_location = None
        route.location_updated_at = None
        earning = self._partner_pay.stage_run(run)
        self._db.commit()
        self._store.forget(route.id)
        return earning

    def log_pay(self, earning: Earning | None, actor: User) -> None:
        self._partner_pay.log(earning, actor)

    def running_for(self, route_id: UUID) -> DeliveryRouteRun | None:
        return self._runs.running_for_route(route_id)

    def _route(self, route_id: UUID) -> DeliveryRoute:
        route = self._routes.get_by_id(route_id)
        if route is None:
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
