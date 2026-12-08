from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import DeliveryVehicleMessages
from app.core.storage import delete_private_document, save_vehicle_document
from app.models.delivery_vehicle import (
    DeliveryVehicle,
    DeliveryVehicleDocument,
    VehicleDocumentType,
    VehicleVerificationStatus,
)
from app.models.user import User
from app.repositories.delivery_vehicle_repository import DeliveryVehicleRepository
from app.services.activity_log_service import ActivityLogService
from app.services.delivery_partner_scope import DeliveryPartnerScope
from app.services.delivery_vehicle_service import ENTITY_TYPE, DeliveryVehicleService
from app.services.notification_service import NotificationService
from app.services.vehicle_in_use import ensure_vehicle_not_in_use

DEFAULT_FILE_NAME = "document"


class VehicleVerificationService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._vehicles = DeliveryVehicleRepository(db)
        self._owned = DeliveryVehicleService(db)
        self._activity_logs = ActivityLogService(db)
        self._partner_scope = DeliveryPartnerScope(db)
        self._notifications = NotificationService(db)

    def save_document(
        self,
        vehicle_id: UUID,
        kind: VehicleDocumentType,
        file: UploadFile,
        actor: User,
        private_upload_dir: str,
    ) -> DeliveryVehicle:
        vehicle = self._owned.get_owned(vehicle_id, actor)
        ensure_vehicle_not_in_use(self._db, vehicle_id, actor.id)
        storage_path, content_type, size_bytes = save_vehicle_document(file, private_upload_dir)
        document = vehicle.document_of(kind)
        replaced_path = document.storage_path if document else None
        if document is None:
            document = DeliveryVehicleDocument(document_type=kind)
            vehicle.documents.append(document)
        document.file_name = file.filename or DEFAULT_FILE_NAME
        document.content_type = content_type
        document.file_size_bytes = size_bytes
        document.storage_path = storage_path
        vehicle.require_new_review()
        try:
            self._vehicles.commit()
        except IntegrityError as exc:
            delete_private_document(storage_path)
            raise ConflictError(DeliveryVehicleMessages.DOCUMENT_CONFLICT) from exc
        except Exception:
            delete_private_document(storage_path)
            raise
        if replaced_path:
            delete_private_document(replaced_path)
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_VEHICLE_DOCUMENT_UPLOADED,
            entity_type=ENTITY_TYPE,
            entity_id=vehicle_id,
            metadata={"document_type": kind.value, "replaced": replaced_path is not None},
        )
        return vehicle

    def get_document(
        self, vehicle_id: UUID, kind: VehicleDocumentType, actor: User
    ) -> DeliveryVehicleDocument:
        document = self._owned.get_owned(vehicle_id, actor).document_of(kind)
        if document is None:
            raise NotFoundError(DeliveryVehicleMessages.DOCUMENT_NOT_FOUND)
        return document

    def submit(self, vehicle_id: UUID, actor: User) -> DeliveryVehicle:
        vehicle = self._owned.get_owned(vehicle_id, actor)
        self._ensure_submittable(vehicle)
        vehicle.verification_status = VehicleVerificationStatus.PENDING
        vehicle.rejection_reason = None
        self._vehicles.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_VEHICLE_SUBMITTED,
            entity_type=ENTITY_TYPE,
            entity_id=vehicle_id,
        )
        self._notifications.notify_delivery_vehicle_submitted(
            actor, vehicle.id, vehicle.name, self._partner_scope.native_admin_of(actor.id)
        )
        return vehicle

    @staticmethod
    def _ensure_submittable(vehicle: DeliveryVehicle) -> None:
        if vehicle.verification_status == VehicleVerificationStatus.PENDING:
            raise ConflictError(DeliveryVehicleMessages.ALREADY_PENDING)
        if vehicle.verification_status == VehicleVerificationStatus.VERIFIED:
            raise ConflictError(DeliveryVehicleMessages.ALREADY_VERIFIED)
        if vehicle.is_motor_vehicle and not vehicle.registration_number:
            raise BusinessRuleError(DeliveryVehicleMessages.REGISTRATION_NUMBER_REQUIRED)
        if vehicle.missing_documents:
            missing = ", ".join(kind.value for kind in vehicle.missing_documents)
            raise BusinessRuleError(
                DeliveryVehicleMessages.DOCUMENTS_MISSING.format(documents=missing)
            )
