from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.messages import DeliveryMessages
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.services.delivery_partner_settings_service import (
    AMOUNT_STEP,
    DeliveryPartnerSettingsService,
)
from app.services.distance import rounded_km
from app.services.pickup_point import PickupPoint


@dataclass(frozen=True)
class InstantQuote:
    distance_km: Decimal
    fee: Decimal


class InstantQuoteService:
    def __init__(self, db: Session) -> None:
        self._requests = DeliveryRequestRepository(db)
        self._settings = DeliveryPartnerSettingsService(db)

    def quote(
        self, pickup: PickupPoint | None, latitude: float, longitude: float
    ) -> InstantQuote:
        if pickup is None:
            raise BusinessRuleError(DeliveryMessages.OPTION_UNAVAILABLE)
        settings = self._settings.current()
        distance = self._requests.distance_km(
            (pickup.latitude, pickup.longitude), (latitude, longitude)
        )
        if distance > settings.service_radius_km:
            raise BusinessRuleError(DeliveryMessages.INSTANT_TOO_FAR)
        distance_km = rounded_km(distance)
        fee = (distance_km * settings.rate_per_km).quantize(AMOUNT_STEP, ROUND_HALF_UP)
        return InstantQuote(distance_km=distance_km, fee=fee)
