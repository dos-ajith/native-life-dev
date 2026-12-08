from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.timezone import naive_app_now
from app.models.delivery_route import DeliveryRoute
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.services.delivery_partner_settings_service import (
    DeliveryPartnerSettings,
    DeliveryPartnerSettingsService,
)

NO_CASH = Decimal(0)


class DeliveryPartnerEligibilityService:
    def __init__(self, db: Session) -> None:
        self._availability = PartnerAvailabilityRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._settings = DeliveryPartnerSettingsService(db)

    def instant_distances_km(self, latitude: float, longitude: float) -> dict[UUID, float]:
        settings = self._settings.current()
        distances = self._free_distances_km(settings, latitude, longitude)
        cash = self._requests.instant_cash_in_hand(distances.keys())
        return {
            partner_id: distance
            for partner_id, distance in distances.items()
            if cash.get(partner_id, NO_CASH) <= settings.cash_in_hand_limit
        }

    def route_run_distances_km(self, route: DeliveryRoute) -> dict[UUID, float]:
        return self._free_distances_km(
            self._settings.current(),
            route.start_latitude,
            route.start_longitude,
            route.village_id,
        )

    def _free_distances_km(
        self,
        settings: DeliveryPartnerSettings,
        latitude: float,
        longitude: float,
        native_village_id: UUID | None = None,
    ) -> dict[UUID, float]:
        return self._availability.free_distances_km(
            latitude,
            longitude,
            settings.service_radius_km,
            settings.oldest_online_location(naive_app_now()),
            native_village_id,
        )
