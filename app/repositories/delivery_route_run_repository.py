from datetime import date
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.delivery_route_run import DeliveryRouteRun


class DeliveryRouteRunRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def running_for_route(
        self, route_id: UUID, for_update: bool = False
    ) -> DeliveryRouteRun | None:
        stmt = select(DeliveryRouteRun).where(
            DeliveryRouteRun.route_id == route_id, DeliveryRouteRun.finished_at.is_(None)
        )
        if for_update:
            stmt = stmt.with_for_update()
        return self._db.scalars(stmt).first()

    def running_for_courier(self, courier_id: UUID) -> DeliveryRouteRun | None:
        return self._db.scalars(
            select(DeliveryRouteRun).where(
                DeliveryRouteRun.courier_id == courier_id, DeliveryRouteRun.finished_at.is_(None)
            )
        ).first()

    def running_for_routes(self, route_ids: list[UUID]) -> dict[UUID, DeliveryRouteRun]:
        if not route_ids:
            return {}
        runs = self._db.scalars(
            select(DeliveryRouteRun).where(
                DeliveryRouteRun.route_id.in_(route_ids), DeliveryRouteRun.finished_at.is_(None)
            )
        )
        return {run.route_id: run for run in runs}

    def latest_for_routes_on(
        self, route_ids: list[UUID], run_date: date
    ) -> dict[UUID, DeliveryRouteRun]:
        if not route_ids:
            return {}
        runs = self._db.scalars(
            select(DeliveryRouteRun)
            .where(
                DeliveryRouteRun.route_id.in_(route_ids),
                or_(DeliveryRouteRun.run_date == run_date, DeliveryRouteRun.finished_at.is_(None)),
            )
            .order_by(DeliveryRouteRun.started_at)
        )
        return {run.route_id: run for run in runs}

    def add(self, run: DeliveryRouteRun) -> DeliveryRouteRun:
        self._db.add(run)
        self._db.flush()
        return run
