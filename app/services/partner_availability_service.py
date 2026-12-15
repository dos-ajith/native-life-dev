from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.config import Settings, get_settings
from app.core.exceptions import AuthorizationError, BusinessRuleError, ConflictError
from app.core.messages import (
    DeliveryVehicleMessages,
    LiveLocationMessages,
    PartnerAvailabilityMessages,
)
from app.core.timezone import app_now, naive_app_now
from app.models.delivery_vehicle import VehicleVerificationStatus
from app.models.partner_availability import PartnerAvailability
from app.models.user import User
from app.repositories.delivery_partner_suspension_repository import (
    DeliveryPartnerSuspensionRepository,
)
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.schemas.delivery_route import LocationUpdate
from app.schemas.partner_availability import GoOnline, PartnerAvailabilityRead
from app.services.activity_log_service import ActivityLogService
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService
from app.services.delivery_vehicle_service import DeliveryVehicleService
from app.services.instant_delivery_retry import InstantDeliveryRetry
from app.services.notification_service import NotificationService

ENTITY_TYPE = "partner_availability"


class PartnerAvailabilityService:
    def __init__(self, db: Session, settings: Settings | None = None) -> None:
        self._db = db
        self._settings = settings or get_settings()
        self._availability = PartnerAvailabilityRepository(db)
        self._suspensions = DeliveryPartnerSuspensionRepository(db)
        self._partner_settings = DeliveryPartnerSettingsService(db)
        self._vehicles = DeliveryVehicleService(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def status(self, actor: User) -> PartnerAvailabilityRead:
        minutes = self._partner_settings.current().auto_offline_minutes
        row = self._availability.get_by_user(actor.id)
        if row is None or not self._is_online(row):
            suspension = self._suspensions.get_active(actor.id)
            return PartnerAvailabilityRead(
                is_online=False,
                auto_offline_minutes=minutes,
                suspension_reason=suspension.reason if suspension is not None else None,
            )
        return PartnerAvailabilityRead.of(row, minutes)

    def go_online(self, payload: GoOnline, actor: User) -> PartnerAvailabilityRead:
        if self._suspensions.get_active(actor.id) is not None:
            raise AuthorizationError(PartnerAvailabilityMessages.SUSPENDED)
        vehicle = self._vehicles.get_owned(payload.vehicle_id, actor)
        if vehicle.verification_status != VehicleVerificationStatus.VERIFIED:
            raise BusinessRuleError(PartnerAvailabilityMessages.VEHICLE_NOT_VERIFIED)
        if not vehicle.is_active:
            raise BusinessRuleError(DeliveryVehicleMessages.INACTIVE)
        self._availability.save_online(
            actor.id, vehicle.id, payload.latitude, payload.longitude, naive_app_now()
        )
        self._availability.commit()
        self._log(
            ActivityAction.DELIVERY_PARTNER_WENT_ONLINE,
            actor,
            actor.id,
            {"vehicle_id": str(vehicle.id)},
        )
        InstantDeliveryRetry(self._db).offer_waiting_to(actor)
        return self.status(actor)

    def go_offline(self, actor: User) -> PartnerAvailabilityRead:
        row = self._availability.get_by_user(actor.id)
        if row is not None and row.is_online:
            row.is_online = False
            self._availability.commit()
            self._log(ActivityAction.DELIVERY_PARTNER_WENT_OFFLINE, actor, actor.id)
        return self.status(actor)

    def report_location(self, payload: LocationUpdate, actor: User) -> None:
        self._ensure_recent(payload.recorded_at)
        row = self._availability.get_by_user(actor.id)
        if row is None or not self._is_online(row):
            raise ConflictError(PartnerAvailabilityMessages.NOT_ONLINE)
        interval = timedelta(seconds=self._settings.delivery_location_min_interval_seconds)
        if naive_app_now() - row.location_updated_at < interval:
            return
        if not self._move(actor.id, payload.latitude, payload.longitude):
            raise ConflictError(PartnerAvailabilityMessages.NOT_ONLINE)
        self._availability.commit()

    def follow_run_location(self, partner_id: UUID, latitude: float, longitude: float) -> None:
        self._move(partner_id, latitude, longitude)

    def take_stale_offline(self) -> int:
        taken = self._availability.take_stale_offline(self._stale_before())
        self._availability.commit()
        for availability_id, partner_id in taken:
            self._log(ActivityAction.DELIVERY_PARTNER_AUTO_OFFLINE, None, partner_id)
            self._notifications.notify_partner_auto_offline(partner_id, availability_id)
        return len(taken)

    def _ensure_recent(self, recorded_at: datetime | None) -> None:
        max_age = timedelta(seconds=self._settings.delivery_location_max_age_seconds)
        if recorded_at is not None and app_now() - recorded_at > max_age:
            raise BusinessRuleError(LiveLocationMessages.STALE)

    def _move(self, partner_id: UUID, latitude: float, longitude: float) -> bool:
        return self._availability.move(
            partner_id, latitude, longitude, naive_app_now(), self._stale_before()
        )

    def _is_online(self, row: PartnerAvailability) -> bool:
        return row.is_online and row.location_updated_at >= self._stale_before()

    def _stale_before(self) -> datetime:
        return self._partner_settings.current().oldest_online_location(naive_app_now())

    def _log(
        self,
        action: str,
        actor: User | None,
        partner_id: UUID,
        metadata: dict[str, str] | None = None,
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=partner_id,
            metadata=metadata,
        )
