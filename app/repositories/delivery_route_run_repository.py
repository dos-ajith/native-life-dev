from datetime import date, datetime
from uuid import UUID

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun, RouteRunStatus
from app.models.delivery_settings import DeliverySettings

UNSTARTED_STATUSES = (
    RouteRunStatus.OFFERING,
    RouteRunStatus.UNASSIGNED,
    RouteRunStatus.ASSIGNED,
)


class DeliveryRouteRunRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get(self, run_id: UUID, for_update: bool = False) -> DeliveryRouteRun | None:
        stmt = select(DeliveryRouteRun).where(DeliveryRouteRun.id == run_id)
        if for_update:
            stmt = stmt.with_for_update()
        return self._db.scalars(stmt).first()

    def open_for_route(
        self, route_id: UUID, for_update: bool = False
    ) -> DeliveryRouteRun | None:
        stmt = select(DeliveryRouteRun).where(
            DeliveryRouteRun.route_id == route_id, DeliveryRouteRun.finished_at.is_(None)
        )
        if for_update:
            stmt = stmt.with_for_update()
        return self._db.scalars(stmt).first()

    def running_for_route(
        self, route_id: UUID, for_update: bool = False
    ) -> DeliveryRouteRun | None:
        stmt = select(DeliveryRouteRun).where(
            DeliveryRouteRun.route_id == route_id,
            DeliveryRouteRun.status == RouteRunStatus.RUNNING,
        )
        if for_update:
            stmt = stmt.with_for_update()
        return self._db.scalars(stmt).first()

    def list_running(self) -> list[DeliveryRouteRun]:
        return list(
            self._db.scalars(
                select(DeliveryRouteRun)
                .where(DeliveryRouteRun.status == RouteRunStatus.RUNNING)
                .order_by(DeliveryRouteRun.started_at)
            )
        )

    def running_for_courier(self, courier_id: UUID) -> DeliveryRouteRun | None:
        return self._db.scalars(
            select(DeliveryRouteRun).where(
                DeliveryRouteRun.courier_id == courier_id,
                DeliveryRouteRun.status == RouteRunStatus.RUNNING,
            )
        ).first()

    def open_for_courier(self, courier_id: UUID) -> list[DeliveryRouteRun]:
        return list(
            self._db.scalars(
                select(DeliveryRouteRun)
                .where(
                    DeliveryRouteRun.courier_id == courier_id,
                    DeliveryRouteRun.finished_at.is_(None),
                )
                .order_by(DeliveryRouteRun.run_date, DeliveryRouteRun.created_at)
            )
        )

    def assigned_to(self, route_id: UUID, courier_id: UUID) -> DeliveryRouteRun | None:
        return self._db.scalars(
            select(DeliveryRouteRun).where(
                DeliveryRouteRun.route_id == route_id,
                DeliveryRouteRun.courier_id == courier_id,
                DeliveryRouteRun.finished_at.is_(None),
            )
        ).first()

    def running_for_routes(self, route_ids: list[UUID]) -> dict[UUID, DeliveryRouteRun]:
        return self._open_by_route(route_ids, RouteRunStatus.RUNNING)

    def open_for_routes(self, route_ids: list[UUID]) -> dict[UUID, DeliveryRouteRun]:
        return self._open_by_route(route_ids, None)

    def _open_by_route(
        self, route_ids: list[UUID], status: RouteRunStatus | None
    ) -> dict[UUID, DeliveryRouteRun]:
        if not route_ids:
            return {}
        stmt = select(DeliveryRouteRun).where(
            DeliveryRouteRun.route_id.in_(route_ids), DeliveryRouteRun.finished_at.is_(None)
        )
        if status is not None:
            stmt = stmt.where(DeliveryRouteRun.status == status)
        return {run.route_id: run for run in self._db.scalars(stmt)}

    def latest_for_routes_on(
        self, route_ids: list[UUID], run_date: date
    ) -> dict[UUID, DeliveryRouteRun]:
        if not route_ids:
            return {}
        runs = self._db.scalars(
            select(DeliveryRouteRun)
            .where(
                DeliveryRouteRun.route_id.in_(route_ids),
                DeliveryRouteRun.status != RouteRunStatus.EXPIRED,
                or_(DeliveryRouteRun.run_date == run_date, DeliveryRouteRun.finished_at.is_(None)),
            )
            .order_by(DeliveryRouteRun.created_at)
        )
        return {run.route_id: run for run in runs}

    def has_run_on(self, route_id: UUID, run_date: date) -> bool:
        return (
            self._db.scalars(
                select(DeliveryRouteRun.id)
                .where(
                    DeliveryRouteRun.route_id == route_id,
                    DeliveryRouteRun.run_date == run_date,
                    DeliveryRouteRun.status != RouteRunStatus.EXPIRED,
                )
                .limit(1)
            ).first()
            is not None
        )

    def courier_on(self, route_id: UUID, run_date: date) -> UUID | None:
        return self._db.scalars(
            select(DeliveryRouteRun.courier_id)
            .where(
                DeliveryRouteRun.route_id == route_id,
                DeliveryRouteRun.run_date == run_date,
                DeliveryRouteRun.courier_id.is_not(None),
            )
            .limit(1)
        ).first()

    def routes_due(self) -> list[tuple[DeliveryRoute, DeliverySettings]]:
        rows = self._db.execute(
            select(DeliveryRoute, DeliverySettings)
            .join(DeliverySettings, DeliverySettings.user_id == DeliveryRoute.user_id)
            .where(DeliveryRoute.is_active)
        )
        return [(route, settings) for route, settings in rows]

    def expire_unstarted_before(self, run_date: date, now: datetime) -> list[UUID]:
        return list(
            self._db.scalars(
                update(DeliveryRouteRun)
                .where(
                    DeliveryRouteRun.run_date < run_date,
                    DeliveryRouteRun.status.in_(UNSTARTED_STATUSES),
                )
                .values(status=RouteRunStatus.EXPIRED, courier_id=None, finished_at=now)
                .returning(DeliveryRouteRun.id)
            )
        )

    def routes_of_courier(self, courier_id: UUID) -> list[DeliveryRoute]:
        return list(
            self._db.scalars(
                select(DeliveryRoute)
                .join(DeliveryRouteRun, DeliveryRouteRun.route_id == DeliveryRoute.id)
                .where(
                    DeliveryRouteRun.courier_id == courier_id,
                    DeliveryRouteRun.finished_at.is_(None),
                )
                .order_by(DeliveryRoute.created_at)
            )
        )

    def add(self, run: DeliveryRouteRun) -> DeliveryRouteRun:
        self._db.add(run)
        self._db.flush()
        return run
