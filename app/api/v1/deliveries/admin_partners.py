from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep, PaginationDep, require_permission
from app.core.messages import DeliveryPartnerMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.delivery_partner import (
    DeliveryPartnerDetailRead,
    DeliveryPartnerListQuery,
    DeliveryPartnerRead,
    DeliveryPartnerStatusChange,
)
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.delivery_partner_management_service import DeliveryPartnerManagementService

router = APIRouter(prefix="/admin/delivery-partners", tags=[ApiTag.ADMIN_DELIVERY_PARTNERS])

PartnerViewerDep = Annotated[
    User, Depends(require_permission(PermissionName.DELIVERY_PARTNER_VIEW))
]
PartnerSuspenderDep = Annotated[
    User, Depends(require_permission(PermissionName.DELIVERY_PARTNER_SUSPEND))
]


@router.get("", response_model=SuccessResponse[Page[DeliveryPartnerRead]])
def list_delivery_partners(
    db: DbSessionDep,
    admin: PartnerViewerDep,
    query: Annotated[DeliveryPartnerListQuery, Depends()],
    pagination: PaginationDep,
) -> SuccessResponse[Page[DeliveryPartnerRead]]:
    items, total = DeliveryPartnerManagementService(db).list_page(admin, query, pagination)
    return SuccessResponse(
        message=DeliveryPartnerMessages.LIST_RETRIEVED, data=Page.create(items, total, pagination)
    )


@router.get("/{partner_id}", response_model=SuccessResponse[DeliveryPartnerDetailRead])
def get_delivery_partner(
    partner_id: UUID, db: DbSessionDep, admin: PartnerViewerDep
) -> SuccessResponse[DeliveryPartnerDetailRead]:
    return SuccessResponse(
        message=DeliveryPartnerMessages.RETRIEVED,
        data=DeliveryPartnerManagementService(db).get(partner_id, admin),
    )


@router.post("/{partner_id}/suspend", response_model=SuccessResponse[DeliveryPartnerDetailRead])
def suspend_delivery_partner(
    partner_id: UUID,
    payload: DeliveryPartnerStatusChange,
    db: DbSessionDep,
    admin: PartnerSuspenderDep,
) -> SuccessResponse[DeliveryPartnerDetailRead]:
    return SuccessResponse(
        message=DeliveryPartnerMessages.SUSPENDED,
        data=DeliveryPartnerManagementService(db).suspend(partner_id, payload.reason, admin),
    )


@router.post(
    "/{partner_id}/reactivate", response_model=SuccessResponse[DeliveryPartnerDetailRead]
)
def reactivate_delivery_partner(
    partner_id: UUID,
    payload: DeliveryPartnerStatusChange,
    db: DbSessionDep,
    admin: PartnerSuspenderDep,
) -> SuccessResponse[DeliveryPartnerDetailRead]:
    return SuccessResponse(
        message=DeliveryPartnerMessages.REACTIVATED,
        data=DeliveryPartnerManagementService(db).reactivate(partner_id, payload.reason, admin),
    )
