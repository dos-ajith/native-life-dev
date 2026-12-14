from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import DbSessionDep, require_permission
from app.core.messages import DeliveryRequestMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.delivery_cash import (
    AdminCashHandoverCreate,
    CashHandoverRead,
    CashInHandPairRead,
)
from app.schemas.response import SuccessResponse
from app.services.admin_delivery_cash_service import AdminDeliveryCashService

router = APIRouter(prefix="/admin/delivery-cash", tags=[ApiTag.ADMIN_DELIVERY_CASH])

CashReceiverDep = Annotated[
    User, Depends(require_permission(PermissionName.DELIVERY_CASH_MARK_RECEIVED))
]


@router.get("/owed", response_model=SuccessResponse[list[CashInHandPairRead]])
def list_cash_owed_to_promoters(
    db: DbSessionDep, reviewer: CashReceiverDep
) -> SuccessResponse[list[CashInHandPairRead]]:
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_OWED_RETRIEVED,
        data=AdminDeliveryCashService(db).list_owed(reviewer),
    )


@router.post(
    "/handovers",
    response_model=SuccessResponse[CashHandoverRead],
    status_code=status.HTTP_201_CREATED,
)
def mark_cash_received(
    payload: AdminCashHandoverCreate, db: DbSessionDep, reviewer: CashReceiverDep
) -> SuccessResponse[CashHandoverRead]:
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_MARKED_RECEIVED,
        data=AdminDeliveryCashService(db).mark_received(payload, reviewer),
    )
