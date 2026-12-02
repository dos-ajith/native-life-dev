from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSessionDep, PaginationDep, require_permission
from app.core.messages import BookingRefundMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.booking_refund import (
    BookingRefundAdminRead,
    BookingRefundListQuery,
    BookingRefundMarkRefunded,
)
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.booking_refund_service import BookingRefundService

RefundViewerDep = Annotated[User, Depends(require_permission(PermissionName.BOOKING_REFUND_VIEW))]
RefundManagerDep = Annotated[
    User, Depends(require_permission(PermissionName.BOOKING_REFUND_MANAGE))
]

router = APIRouter(prefix="/admin/booking-refunds", tags=[ApiTag.ADMIN_BOOKING_REFUNDS])


@router.get("", response_model=SuccessResponse[Page[BookingRefundAdminRead]])
def list_booking_refunds(
    db: DbSessionDep,
    _: RefundViewerDep,
    params: PaginationDep,
    query: Annotated[BookingRefundListQuery, Query()],
) -> SuccessResponse[Page[BookingRefundAdminRead]]:
    refunds, total = BookingRefundService(db).list(query.status, params)
    return SuccessResponse(
        message=BookingRefundMessages.LIST_RETRIEVED,
        data=Page[BookingRefundAdminRead].create(items=refunds, total=total, params=params),
    )


@router.get("/{refund_id}", response_model=SuccessResponse[BookingRefundAdminRead])
def get_booking_refund(
    refund_id: UUID, db: DbSessionDep, _: RefundViewerDep
) -> SuccessResponse[BookingRefundAdminRead]:
    return SuccessResponse(
        message=BookingRefundMessages.RETRIEVED, data=BookingRefundService(db).get(refund_id)
    )


@router.post("/{refund_id}/mark-refunded", response_model=SuccessResponse[BookingRefundAdminRead])
def mark_booking_refund_refunded(
    refund_id: UUID,
    payload: BookingRefundMarkRefunded,
    db: DbSessionDep,
    current_user: RefundManagerDep,
) -> SuccessResponse[BookingRefundAdminRead]:
    refund = BookingRefundService(db).mark_refunded(refund_id, payload, current_user)
    return SuccessResponse(message=BookingRefundMessages.MARKED_REFUNDED, data=refund)
