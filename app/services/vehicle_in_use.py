from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.messages import PartnerAvailabilityMessages
from app.core.timezone import naive_app_now
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService


def ensure_vehicle_not_in_use(db: Session, vehicle_id: UUID, partner_id: UUID) -> None:
    row = PartnerAvailabilityRepository(db).get_by_user(partner_id)
    if row is None or not row.is_online or row.vehicle_id != vehicle_id:
        return
    settings = DeliveryPartnerSettingsService(db).current()
    if row.location_updated_at >= settings.oldest_online_location(naive_app_now()):
        raise ConflictError(PartnerAvailabilityMessages.VEHICLE_IN_USE)
