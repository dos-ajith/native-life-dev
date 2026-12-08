from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)
from app.core.messages import DeliveryVehicleMessages
from app.models.delivery_vehicle import (
    DeliveryVehicle,
    DeliveryVehicleDocument,
    VehicleDocumentType,
    VehicleVerificationStatus,
)
from app.models.user import User
from app.repositories.delivery_vehicle_repository import DeliveryVehicleRepository
from app.schemas.pagination import PaginationParams
from app.services.activity_log_service import ActivityLogService
from app.services.authorization_service import is_super_admin
from app.services.delivery_partner_scope import DeliveryPartnerScope
from app.services.delivery_vehicle_service import ENTITY_TYPE
from app.services.notification_service import NotificationService


class VehicleReviewService:
    def __init__(self, db: Session) -> None:
        self._vehicles = DeliveryVehicleRepository(db)
        self._scope = DeliveryPartnerScope(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_for_review(
        self,
        verification_status: VehicleVerificationStatus,
        params: PaginationParams,
        reviewer: User,
    ) -> tuple[list[DeliveryVehicle], int]:
        return self._vehicles.list_for_review(
            verification_status, params, self._jurisdiction(reviewer)
        )

    def get(self, vehicle_id: UUID, reviewer: User) -> DeliveryVehicle:
        vehicle = self._vehicles.get_of_partner(vehicle_id, self._jurisdiction(reviewer))
        if vehicle is None:
            raise NotFoundError(DeliveryVehicleMessages.NOT_FOUND)
        return vehicle

    def get_document(
        self, vehicle_id: UUID, kind: VehicleDocumentType, reviewer: User
    ) -> DeliveryVehicleDocument:
        document = self.get(vehicle_id, reviewer).document_of(kind)
        if document is None:
            raise NotFoundError(DeliveryVehicleMessages.DOCUMENT_NOT_FOUND)
        return document

    def approve(self, vehicle_id: UUID, reviewer: User) -> DeliveryVehicle:
        vehicle = self._pending(vehicle_id, reviewer)
        vehicle.verification_status = VehicleVerificationStatus.VERIFIED
        vehicle.rejection_reason = None
        self._vehicles.commit()
        self._log(ActivityAction.DELIVERY_VEHICLE_APPROVED, vehicle, reviewer)
        self._notifications.notify_delivery_vehicle_verified(
            vehicle.user_id, reviewer, vehicle.id, vehicle.name
        )
        return vehicle

    def reject(self, vehicle_id: UUID, rejection_reason: str, reviewer: User) -> DeliveryVehicle:
        vehicle = self._pending(vehicle_id, reviewer)
        vehicle.verification_status = VehicleVerificationStatus.REJECTED
        vehicle.rejection_reason = rejection_reason
        self._vehicles.commit()
        self._log(ActivityAction.DELIVERY_VEHICLE_REJECTED, vehicle, reviewer)
        self._notifications.notify_delivery_vehicle_rejected(
            vehicle.user_id, reviewer, vehicle.id, vehicle.name, rejection_reason
        )
        return vehicle

    def _pending(self, vehicle_id: UUID, reviewer: User) -> DeliveryVehicle:
        vehicle = self.get(vehicle_id, reviewer)
        if vehicle.user_id == reviewer.id:
            raise AuthorizationError(DeliveryVehicleMessages.CANNOT_REVIEW_OWN)
        self._vehicles.lock(vehicle)
        if vehicle.verification_status != VehicleVerificationStatus.PENDING:
            raise ConflictError(DeliveryVehicleMessages.NOT_PENDING)
        return vehicle

    def _jurisdiction(self, reviewer: User) -> UUID | None:
        if is_super_admin(reviewer):
            return None
        village_id = self._scope.village_of(reviewer)
        if village_id is None:
            raise BusinessRuleError(DeliveryVehicleMessages.JURISDICTION_NOT_SET)
        return village_id

    def _log(self, action: str, vehicle: DeliveryVehicle, reviewer: User) -> None:
        self._activity_logs.log(
            actor=reviewer,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=vehicle.id,
            metadata={"partner_id": str(vehicle.user_id)},
        )
