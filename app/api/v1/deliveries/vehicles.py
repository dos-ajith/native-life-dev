from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import DbSessionDep, SettingsDep
from app.api.v1.deliveries.permissions import DeliveryPartnerDep
from app.core.messages import DeliveryVehicleMessages
from app.core.openapi_tags import ApiTag
from app.models.delivery_vehicle import VehicleDocumentType
from app.schemas.delivery_vehicle import (
    DeliveryVehicleCreate,
    DeliveryVehicleUpdate,
    OwnDeliveryVehicleRead,
)
from app.schemas.response import SuccessResponse
from app.services.delivery_vehicle_service import DeliveryVehicleService
from app.services.vehicle_verification_service import VehicleVerificationService

router = APIRouter(prefix="/me/delivery-vehicles", tags=[ApiTag.DELIVERY_VEHICLES])


@router.get("", response_model=SuccessResponse[list[OwnDeliveryVehicleRead]])
def list_my_vehicles(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[list[OwnDeliveryVehicleRead]]:
    vehicles = DeliveryVehicleService(db).list_for(current_user)
    return SuccessResponse(
        message=DeliveryVehicleMessages.LIST_RETRIEVED,
        data=[OwnDeliveryVehicleRead.model_validate(vehicle) for vehicle in vehicles],
    )


@router.post(
    "", response_model=SuccessResponse[OwnDeliveryVehicleRead], status_code=status.HTTP_201_CREATED
)
def create_my_vehicle(
    payload: DeliveryVehicleCreate, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[OwnDeliveryVehicleRead]:
    vehicle = DeliveryVehicleService(db).create(payload, current_user)
    return SuccessResponse(
        message=DeliveryVehicleMessages.CREATED, data=OwnDeliveryVehicleRead.model_validate(vehicle)
    )


@router.get("/{vehicle_id}", response_model=SuccessResponse[OwnDeliveryVehicleRead])
def get_my_vehicle(
    vehicle_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[OwnDeliveryVehicleRead]:
    vehicle = DeliveryVehicleService(db).get_owned(vehicle_id, current_user)
    return SuccessResponse(
        message=DeliveryVehicleMessages.RETRIEVED,
        data=OwnDeliveryVehicleRead.model_validate(vehicle),
    )


@router.patch("/{vehicle_id}", response_model=SuccessResponse[OwnDeliveryVehicleRead])
def update_my_vehicle(
    vehicle_id: UUID,
    payload: DeliveryVehicleUpdate,
    db: DbSessionDep,
    current_user: DeliveryPartnerDep,
) -> SuccessResponse[OwnDeliveryVehicleRead]:
    vehicle = DeliveryVehicleService(db).update(vehicle_id, payload, current_user)
    return SuccessResponse(
        message=DeliveryVehicleMessages.UPDATED, data=OwnDeliveryVehicleRead.model_validate(vehicle)
    )


@router.delete("/{vehicle_id}", response_model=SuccessResponse[None])
def delete_my_vehicle(
    vehicle_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[None]:
    DeliveryVehicleService(db).delete(vehicle_id, current_user)
    return SuccessResponse(message=DeliveryVehicleMessages.DELETED, data=None)


@router.put(
    "/{vehicle_id}/documents/{document_type}",
    response_model=SuccessResponse[OwnDeliveryVehicleRead],
)
def save_my_vehicle_document(
    vehicle_id: UUID,
    document_type: VehicleDocumentType,
    file: Annotated[UploadFile, File()],
    db: DbSessionDep,
    settings: SettingsDep,
    current_user: DeliveryPartnerDep,
) -> SuccessResponse[OwnDeliveryVehicleRead]:
    vehicle = VehicleVerificationService(db).save_document(
        vehicle_id, document_type, file, current_user, settings.private_upload_dir
    )
    return SuccessResponse(
        message=DeliveryVehicleMessages.DOCUMENT_SAVED,
        data=OwnDeliveryVehicleRead.model_validate(vehicle),
    )


@router.get("/{vehicle_id}/documents/{document_type}")
def download_my_vehicle_document(
    vehicle_id: UUID,
    document_type: VehicleDocumentType,
    db: DbSessionDep,
    current_user: DeliveryPartnerDep,
) -> FileResponse:
    document = VehicleVerificationService(db).get_document(vehicle_id, document_type, current_user)
    return FileResponse(
        path=document.storage_path,
        media_type=document.content_type,
        filename=document.file_name,
    )


@router.post("/{vehicle_id}/submit", response_model=SuccessResponse[OwnDeliveryVehicleRead])
def submit_my_vehicle(
    vehicle_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[OwnDeliveryVehicleRead]:
    vehicle = VehicleVerificationService(db).submit(vehicle_id, current_user)
    return SuccessResponse(
        message=DeliveryVehicleMessages.SUBMITTED,
        data=OwnDeliveryVehicleRead.model_validate(vehicle),
    )
