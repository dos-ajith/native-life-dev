from uuid import UUID

from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.schemas.promoter_route import PromoterRouteRead
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_route_service import DeliveryRouteService


class PromoterRouteStatusService:
    def __init__(self, db: Session) -> None:
        self._routes = DeliveryRouteService(db)
        self._runs = DeliveryRouteRunRepository(db)

    def list_for(self, actor: User) -> list[PromoterRouteRead]:
        routes = self._routes.list_for(actor)
        runs = self._runs.latest_for_routes_on(
            [route.id for route in routes], deal_clock_now().date()
        )
        return [PromoterRouteRead.of(route, runs.get(route.id)) for route in routes]

    def get_owned(self, route_id: UUID, actor: User) -> PromoterRouteRead:
        route = self._routes.get_owned(route_id, actor)
        runs = self._runs.latest_for_routes_on([route.id], deal_clock_now().date())
        return PromoterRouteRead.of(route, runs.get(route.id))
