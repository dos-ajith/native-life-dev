from uuid import UUID

from fastapi import APIRouter

from app.api.deps import CurrentActiveUserDep, DbSessionDep
from app.core.messages import DealMessages
from app.core.openapi_tags import ApiTag
from app.schemas.deal import DealRead
from app.schemas.deal_hold import DealHoldCreate, DealHoldRead
from app.schemas.response import SuccessResponse
from app.services.deal_hold_service import DealHoldService

router = APIRouter(prefix="/deals", tags=[ApiTag.DEAL_HOLD])


@router.post("/{deal_id}/hold", response_model=SuccessResponse[DealRead])
def hold_deal(
    deal_id: UUID, payload: DealHoldCreate, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[DealRead]:
    deal = DealHoldService(db).hold(deal_id, current_user, payload.reason)
    return SuccessResponse(message=DealMessages.HELD, data=deal)


@router.post("/{deal_id}/release-hold", response_model=SuccessResponse[DealRead])
def release_deal_hold(
    deal_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[DealRead]:
    deal = DealHoldService(db).release(deal_id, current_user)
    return SuccessResponse(message=DealMessages.HOLD_RELEASED, data=deal)


@router.get("/{deal_id}/holds", response_model=SuccessResponse[list[DealHoldRead]])
def list_deal_holds(
    deal_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[list[DealHoldRead]]:
    holds = DealHoldService(db).list_history(deal_id, current_user)
    return SuccessResponse(message=DealMessages.HOLDS_RETRIEVED, data=holds)
