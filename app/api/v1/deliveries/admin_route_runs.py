from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep, require_permission
from app.core.messages import DeliveryRouteRunMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.courier import RouteRunRead
from app.schemas.response import SuccessResponse
from app.schemas.route_run_admin import RouteRunAwaitingCashRead, RouteRunFinishOverride
from app.services.route_run_override_service import RouteRunOverrideService

router = APIRouter(
    prefix="/admin/delivery-route-runs", tags=[ApiTag.ADMIN_ROUTE_RUNS_AWAITING_CASH]
)

DeliveryPartnerReviewDep = Annotated[
    User, Depends(require_permission(PermissionName.DELIVERY_PARTNER_REVIEW))
]


@router.get("/awaiting-cash", response_model=SuccessResponse[list[RouteRunAwaitingCashRead]])
def list_route_runs_awaiting_cash(
    db: DbSessionDep, reviewer: DeliveryPartnerReviewDep
) -> SuccessResponse[list[RouteRunAwaitingCashRead]]:
    return SuccessResponse(
        message=DeliveryRouteRunMessages.AWAITING_CASH_RETRIEVED,
        data=RouteRunOverrideService(db).list_awaiting_cash(reviewer),
    )


@router.post("/{run_id}/finish", response_model=SuccessResponse[RouteRunRead])
def finish_route_run_without_cash(
    run_id: UUID,
    payload: RouteRunFinishOverride,
    db: DbSessionDep,
    reviewer: DeliveryPartnerReviewDep,
) -> SuccessResponse[RouteRunRead]:
    run = RouteRunOverrideService(db).finish(run_id, payload.reason, reviewer)
    return SuccessResponse(
        message=DeliveryRouteRunMessages.FINISHED_BY_ADMIN, data=RouteRunRead.of(run)
    )
