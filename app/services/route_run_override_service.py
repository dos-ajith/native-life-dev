from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError, NotFoundError
from app.core.messages import DeliveryRouteRunMessages
from app.models.delivery_request import DeliveryRequest
from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun, RouteRunStatus
from app.models.notification import NotificationType
from app.models.user import User
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.schemas.courier import RouteRunRead, RunPartnerRead
from app.schemas.route_run_admin import RouteRunAwaitingCashRead
from app.services.activity_log_service import ActivityLogService
from app.services.delivery_partner_scope import DeliveryPartnerScope
from app.services.delivery_route_run_service import ENTITY_TYPE, DeliveryRouteRunService
from app.services.notification_service import NotificationService

ZERO = Decimal(0)


def _person(user: User) -> RunPartnerRead:
    return RunPartnerRead(id=user.id, name=f"{user.first_name} {user.last_name}", phone=user.phone)


class RouteRunOverrideService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._runs = DeliveryRouteRunRepository(db)
        self._routes = DeliveryRouteRepository(db)
        self._run_flow = DeliveryRouteRunService(db)
        self._scope = DeliveryPartnerScope(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_awaiting_cash(self, reviewer: User) -> list[RouteRunAwaitingCashRead]:
        reads = []
        for run in self._runs.list_running():
            if not self._covers(run, reviewer):
                continue
            cash = self._run_flow.unreceived_cash(run)
            route = self._routes.get_by_id(run.route_id)
            if cash and route is not None:
                reads.append(self._read(run, route, cash))
        return reads

    def finish(self, run_id: UUID, reason: str, reviewer: User) -> DeliveryRouteRun:
        run = self._runs.get(run_id, for_update=True)
        route = self._routes.get_by_id(run.route_id) if run is not None else None
        if run is None or route is None or not self._covers(run, reviewer):
            raise NotFoundError(DeliveryRouteRunMessages.RUN_NOT_FOUND)
        if run.status != RouteRunStatus.RUNNING:
            raise ConflictError(DeliveryRouteRunMessages.NOT_RUNNING)
        self._run_flow.ensure_no_open_stops(run)
        if not self._run_flow.unreceived_cash(run):
            raise ConflictError(DeliveryRouteRunMessages.NO_CASH_WAITING)
        run.finish_overridden_by_id = reviewer.id
        run.finish_override_reason = reason
        earning = self._run_flow.close(run, route)
        self._activity_logs.log(
            actor=reviewer,
            action=ActivityAction.DELIVERY_ROUTE_RUN_FINISH_OVERRIDDEN,
            entity_type=ENTITY_TYPE,
            entity_id=run.id,
            metadata={"route_id": str(run.route_id), "run_date": run.run_date.isoformat()},
        )
        self._run_flow.log_pay(earning, reviewer)
        self._notify(run, route, reviewer)
        return run

    def _covers(self, run: DeliveryRouteRun, reviewer: User) -> bool:
        return run.courier_id is not None and self._scope.covers(reviewer, run.courier_id)

    def _notify(self, run: DeliveryRouteRun, route: DeliveryRoute, reviewer: User) -> None:
        recipients = [route.user_id, run.courier_id]
        for recipient_id in recipients:
            if recipient_id is not None:
                self._notifications.notify_route_courier_change(
                    recipient_id,
                    reviewer.id,
                    NotificationType.DELIVERY_RUN_FINISHED_BY_ADMIN,
                    route.id,
                    route.name,
                )

    @staticmethod
    def _read(
        run: DeliveryRouteRun, route: DeliveryRoute, cash: list[DeliveryRequest]
    ) -> RouteRunAwaitingCashRead:
        base = RouteRunRead.of(run)
        return RouteRunAwaitingCashRead(
            **{name: getattr(base, name) for name in RouteRunRead.model_fields},
            route_name=route.name,
            promoter=_person(route.promoter),
            cash_in_hand=sum((item.cash_collected_amount or ZERO for item in cash), ZERO),
            collection_count=len(cash),
        )
