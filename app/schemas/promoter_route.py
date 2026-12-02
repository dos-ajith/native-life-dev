from datetime import datetime

from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun
from app.schemas.courier import RouteState
from app.schemas.delivery_route import DeliveryRouteRead


def run_state(run: DeliveryRouteRun | None) -> RouteState:
    if run is None:
        return RouteState.NOT_STARTED
    if run.finished_at is None:
        return RouteState.IN_PROGRESS
    return RouteState.COMPLETED


class PromoterRouteRead(DeliveryRouteRead):
    state: RouteState
    run_started_at: datetime | None

    @classmethod
    def of(cls, route: DeliveryRoute, run: DeliveryRouteRun | None) -> "PromoterRouteRead":
        base = DeliveryRouteRead.from_route(route)
        return cls(
            **{name: getattr(base, name) for name in DeliveryRouteRead.model_fields},
            state=run_state(run),
            run_started_at=run.started_at if run is not None else None,
        )
