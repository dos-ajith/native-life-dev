from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import DeliveryVehicleMessages
from app.core.storage import delete_private_document
from app.models.delivery_vehicle import DeliveryVehicle, VehicleVerificationStatus
from app.models.user import User
from app.repositories.delivery_vehicle_repository import DeliveryVehicleRepository
from app.schemas.delivery_vehicle import DeliveryVehicleCreate, DeliveryVehicleUpdate
from app.services.activity_log_service import ActivityLogService
from app.services.vehicle_in_use import ensure_vehicle_not_in_use

ENTITY_TYPE = "delivery_vehicle"
REVIEWED_FIELDS = frozenset({"vehicle_type", "registration_number"})


class DeliveryVehicleService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._vehicles = DeliveryVehicleRepository(db)
        self._activity_logs = ActivityLogService(db)

    def list_for(self, actor: User) -> list[DeliveryVehicle]:
        return self._vehicles.list_by_user(actor.id)

    def get_owned(self, vehicle_id: UUID, actor: User) -> DeliveryVehicle:
        vehicle = self._vehicles.get_by_id(vehicle_id)
        if vehicle is None or vehicle.user_id != actor.id:
            raise NotFoundError(DeliveryVehicleMessages.NOT_FOUND)
        return vehicle

    def create(self, payload: DeliveryVehicleCreate, actor: User) -> DeliveryVehicle:
        vehicle = DeliveryVehicle(user_id=actor.id, **payload.model_dump())
        vehicle.require_new_review()
        self._vehicles.add(vehicle)
        self._vehicles.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_VEHICLE_CREATED,
            entity_type=ENTITY_TYPE,
            entity_id=vehicle.id,
            metadata={"vehicle_type": vehicle.vehicle_type.value},
        )
        return vehicle

    def update(
        self, vehicle_id: UUID, payload: DeliveryVehicleUpdate, actor: User
    ) -> DeliveryVehicle:
        vehicle = self.get_owned(vehicle_id, actor)
        changes = payload.model_dump(exclude_none=True)
        needs_review = any(
            field in REVIEWED_FIELDS and getattr(vehicle, field) != value
            for field, value in changes.items()
        )
        if needs_review or changes.get("is_active") is False:
            ensure_vehicle_not_in_use(self._db, vehicle_id, actor.id)
        for field, value in changes.items():
            setattr(vehicle, field, value)
        if needs_review:
            vehicle.require_new_review()
        verified = vehicle.verification_status == VehicleVerificationStatus.VERIFIED
        if changes.get("is_active") and not verified:
            self._db.rollback()
            raise BusinessRuleError(DeliveryVehicleMessages.NOT_VERIFIED_FOR_ACTIVATION)
        self._vehicles.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_VEHICLE_UPDATED,
            entity_type=ENTITY_TYPE,
            entity_id=vehicle_id,
            metadata={"updated_fields": list(changes.keys())},
        )
        return vehicle

    def delete(self, vehicle_id: UUID, actor: User) -> None:
        vehicle = self.get_owned(vehicle_id, actor)
        ensure_vehicle_not_in_use(self._db, vehicle_id, actor.id)
        if self._vehicles.is_used_by_open_run(vehicle_id):
            raise ConflictError(DeliveryVehicleMessages.IN_USE)
        storage_paths = [document.storage_path for document in vehicle.documents]
        self._vehicles.delete(vehicle)
        self._vehicles.commit()
        for storage_path in storage_paths:
            delete_private_document(storage_path)
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_VEHICLE_DELETED,
            entity_type=ENTITY_TYPE,
            entity_id=vehicle_id,
        )
