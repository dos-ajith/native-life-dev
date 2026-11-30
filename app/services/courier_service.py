from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import DeliveryRouteMessages
from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun
from app.models.delivery_vehicle import DeliveryVehicle
from app.models.user import User
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.user_repository import UserRepository
from app.schemas.courier import (
    CourierProfileRead,
    CourierPromoterRead,
    CourierRouteRead,
    RouteRunRead,
)
from app.schemas.delivery_route import DeliveryRouteRead
from app.schemas.delivery_vehicle import DeliveryVehicleRead


def _assigned_vehicle(routes: list[DeliveryRoute]) -> DeliveryVehicle | None:
    return next(
        (route.vehicle for route in routes if route.is_active and route.vehicle is not None),
        None,
    )


def run_read(run: DeliveryRouteRun) -> RouteRunRead:
    return RouteRunRead(
        id=run.id,
        route_id=run.route_id,
        run_date=run.run_date,
        started_at=run.started_at,
        finished_at=run.finished_at,
        vehicle=DeliveryVehicleRead.model_validate(run.vehicle) if run.vehicle else None,
    )


def courier_route_read(route: DeliveryRoute, run: DeliveryRouteRun | None) -> CourierRouteRead:
    base = DeliveryRouteRead.from_route(route)
    return CourierRouteRead(
        **{name: getattr(base, name) for name in DeliveryRouteRead.model_fields},
        active_run=run_read(run) if run is not None else None,
    )


class CourierService:
    def __init__(self, db: Session) -> None:
        self._routes = DeliveryRouteRepository(db)
        self._users = UserRepository(db)
        self._runs = DeliveryRouteRunRepository(db)

    def profile(self, actor: User) -> CourierProfileRead:
        promoter = self._users.get_by_id(actor.promoter_id) if actor.promoter_id else None
        vehicle = _assigned_vehicle(self._routes.list_by_courier(actor.id))
        return CourierProfileRead(
            id=actor.id,
            first_name=actor.first_name,
            last_name=actor.last_name,
            email=actor.email,
            phone=actor.phone,
            promoter=(
                CourierPromoterRead(
                    id=promoter.id,
                    name=f"{promoter.first_name} {promoter.last_name}",
                    phone=promoter.phone,
                )
                if promoter is not None
                else None
            ),
            vehicle=DeliveryVehicleRead.model_validate(vehicle) if vehicle is not None else None,
            courier_pay_per_delivery=actor.courier_pay_per_delivery,
        )

    def list_routes(self, actor: User) -> list[CourierRouteRead]:
        return self._reads(self._routes.list_by_courier(actor.id))

    def get_route(self, route_id: UUID, actor: User) -> CourierRouteRead:
        route = self._routes.get_by_id(route_id)
        if route is None or route.courier_id != actor.id:
            raise NotFoundError(DeliveryRouteMessages.NOT_FOUND)
        return self._reads([route])[0]

    def _reads(self, routes: list[DeliveryRoute]) -> list[CourierRouteRead]:
        runs = self._runs.running_for_routes([route.id for route in routes])
        return [courier_route_read(route, runs.get(route.id)) for route in routes]
