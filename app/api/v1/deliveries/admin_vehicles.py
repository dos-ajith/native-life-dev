from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.deps import DbSessionDep, PaginationDep, require_permission
from app.core.messages import DeliveryVehicleMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.delivery_vehicle import VehicleDocumentType, VehicleVerificationStatus
from app.models.user import User
from app.schemas.delivery_vehicle import DeliveryVehicleReject, DeliveryVehicleReviewRead
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.vehicle_review_service import VehicleReviewService

router = APIRouter(
    prefix="/admin/delivery-vehicles", tags=[ApiTag.ADMIN_DELIVERY_VEHICLE_REVIEW]
)

DeliveryPartnerReviewDep = Annotated[
    User, Depends(require_permission(PermissionName.DELIVERY_PARTNER_REVIEW))
]


@router.get("", response_model=SuccessResponse[Page[DeliveryVehicleReviewRead]])
def list_delivery_vehicles_for_review(
    db: DbSessionDep,
    reviewer: DeliveryPartnerReviewDep,
    params: PaginationDep,
    verification_status: VehicleVerificationStatus = VehicleVerificationStatus.PENDING,
) -> SuccessResponse[Page[DeliveryVehicleReviewRead]]:
    items, total = VehicleReviewService(db).list_for_review(verification_status, params, reviewer)
    page = Page[DeliveryVehicleReviewRead].create(
        items=[DeliveryVehicleReviewRead.model_validate(item) for item in items],
        total=total,
        params=params,
    )
    return SuccessResponse(message=DeliveryVehicleMessages.LIST_RETRIEVED, data=page)


@router.get("/{vehicle_id}", response_model=SuccessResponse[DeliveryVehicleReviewRead])
def get_delivery_vehicle_for_review(
    vehicle_id: UUID, db: DbSessionDep, reviewer: DeliveryPartnerReviewDep
) -> SuccessResponse[DeliveryVehicleReviewRead]:
    vehicle = VehicleReviewService(db).get(vehicle_id, reviewer)
    return SuccessResponse(
        message=DeliveryVehicleMessages.RETRIEVED,
        data=DeliveryVehicleReviewRead.model_validate(vehicle),
    )


@router.get("/{vehicle_id}/documents/{document_type}")
def download_delivery_vehicle_document_for_review(
    vehicle_id: UUID,
    document_type: VehicleDocumentType,
    db: DbSessionDep,
    reviewer: DeliveryPartnerReviewDep,
) -> FileResponse:
    document = VehicleReviewService(db).get_document(vehicle_id, document_type, reviewer)
    return FileResponse(
        path=document.storage_path,
        media_type=document.content_type,
        filename=document.file_name,
    )


@router.post("/{vehicle_id}/approve", response_model=SuccessResponse[DeliveryVehicleReviewRead])
def approve_delivery_vehicle(
    vehicle_id: UUID, db: DbSessionDep, reviewer: DeliveryPartnerReviewDep
) -> SuccessResponse[DeliveryVehicleReviewRead]:
    vehicle = VehicleReviewService(db).approve(vehicle_id, reviewer)
    return SuccessResponse(
        message=DeliveryVehicleMessages.APPROVED,
        data=DeliveryVehicleReviewRead.model_validate(vehicle),
    )


@router.post("/{vehicle_id}/reject", response_model=SuccessResponse[DeliveryVehicleReviewRead])
def reject_delivery_vehicle(
    vehicle_id: UUID,
    payload: DeliveryVehicleReject,
    db: DbSessionDep,
    reviewer: DeliveryPartnerReviewDep,
) -> SuccessResponse[DeliveryVehicleReviewRead]:
    vehicle = VehicleReviewService(db).reject(vehicle_id, payload.rejection_reason, reviewer)
    return SuccessResponse(
        message=DeliveryVehicleMessages.REJECTED,
        data=DeliveryVehicleReviewRead.model_validate(vehicle),
    )
