import logging
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun, RouteRunStatus
from app.models.delivery_settings import DeliverySettings
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.services.activity_log_service import ActivityLogService
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService
from app.services.route_run_search import ENTITY_TYPE, RouteRunSearch

logger = logging.getLogger("app.route_runs")


def is_offer_time(settings: DeliverySettings, now: datetime, lead: timedelta) -> bool:
    if now.isoweekday() not in settings.working_days:
        return False
    opens_at = datetime.combine(now.date(), settings.route_start_time) - lead
    return opens_at <= now and now.time() <= settings.route_end_time


class RouteRunScheduler:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._runs = DeliveryRouteRunRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._search = RouteRunSearch(db)
        self._settings = DeliveryPartnerSettingsService(db)
        self._activity_logs = ActivityLogService(db)

    def schedule_due(self) -> int:
        now = deal_clock_now()
        self._expire_unstarted(now.date(), now)
        lead = timedelta(minutes=self._settings.current().run_offer_lead_minutes)
        scheduled = 0
        for route, settings in self._runs.routes_due():
            if is_offer_time(settings, now, lead):
                scheduled += self._schedule(route, now.date())
        return scheduled

    def _schedule(self, route: DeliveryRoute, today: date) -> int:
        route_id = route.id
        try:
            if self._runs.has_run_on(route_id, today) or (
                self._runs.open_for_route(route_id) is not None
            ):
                return 0
            if not self._requests.list_accepted_stops(route_id, today):
                return 0
            run = self._runs.add(
                DeliveryRouteRun(
                    route_id=route_id, run_date=today, status=RouteRunStatus.OFFERING
                )
            )
            self._db.commit()
            self._log(run, ActivityAction.DELIVERY_ROUTE_RUN_SCHEDULED)
            self._search.start(run, None)
        except Exception:
            self._db.rollback()
            logger.exception("Could not schedule the run of route %s", route_id)
            return 0
        return 1

    def _expire_unstarted(self, today: date, now: datetime) -> None:
        expired = self._runs.expire_unstarted_before(today, now)
        self._db.commit()
        for run_id in expired:
            self._search.withdraw(run_id, None)
            self._activity_logs.log(
                actor=None,
                action=ActivityAction.DELIVERY_ROUTE_RUN_EXPIRED,
                entity_type=ENTITY_TYPE,
                entity_id=run_id,
            )

    def _log(self, run: DeliveryRouteRun, action: str) -> None:
        self._activity_logs.log(
            actor=None,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=run.id,
            metadata={"route_id": str(run.route_id), "run_date": run.run_date.isoformat()},
        )
