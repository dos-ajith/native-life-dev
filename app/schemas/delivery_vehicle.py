from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.delivery_vehicle import (
    REGISTRATION_NUMBER_LENGTH,
    VEHICLE_NAME_LENGTH,
    VehicleDocumentType,
    VehicleType,
    VehicleVerificationStatus,
)
from app.schemas.base import BaseReadSchema
from app.schemas.user import UserSummaryRead
from app.schemas.validators import NonBlankStr

REJECTION_REASON_LENGTH = 1000

VehicleName = Annotated[NonBlankStr, Field(max_length=VEHICLE_NAME_LENGTH)]
RegistrationNumber = Annotated[NonBlankStr, Field(max_length=REGISTRATION_NUMBER_LENGTH)]
RejectionReason = Annotated[NonBlankStr, Field(max_length=REJECTION_REASON_LENGTH)]


class DeliveryVehicleCreate(BaseModel):
    vehicle_type: VehicleType
    name: VehicleName
    is_active: bool = True
    registration_number: RegistrationNumber | None = None


class DeliveryVehicleUpdate(BaseModel):
    vehicle_type: VehicleType | None = None
    name: VehicleName | None = None
    is_active: bool | None = None
    registration_number: RegistrationNumber | None = None


class DeliveryVehicleRead(BaseReadSchema):
    id: UUID
    vehicle_type: VehicleType
    name: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class VehicleDocumentRead(BaseReadSchema):
    id: UUID
    document_type: VehicleDocumentType
    file_name: str
    content_type: str
    file_size_bytes: int
    updated_at: datetime


class OwnDeliveryVehicleRead(DeliveryVehicleRead):
    registration_number: str | None
    verification_status: VehicleVerificationStatus
    rejection_reason: str | None
    documents: list[VehicleDocumentRead]
    missing_documents: list[VehicleDocumentType]


class DeliveryVehicleReviewRead(OwnDeliveryVehicleRead):
    partner: UserSummaryRead


class DeliveryVehicleReject(BaseModel):
    rejection_reason: RejectionReason


class TeamVehicleRead(DeliveryVehicleRead):
    courier_id: UUID | None = None
    courier_name: str | None = None
