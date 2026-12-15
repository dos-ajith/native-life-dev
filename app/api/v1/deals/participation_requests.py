from uuid import UUID

from fastapi import APIRouter

from app.api.deps import CurrentActiveUserDep, DbSessionDep
from app.core.messages import ParticipationRequestMessages
from app.core.openapi_tags import ApiTag
from app.schemas.deal import DealRead
from app.schemas.participation_request import ParticipationRequestRead
from app.schemas.response import SuccessResponse
from app.services.participation_request_service import ParticipationRequestService

router = APIRouter(prefix="/me/participation-requests", tags=[ApiTag.DEAL_PARTICIPATION_REQUESTS])


@router.get("", response_model=SuccessResponse[list[ParticipationRequestRead]])
def list_my_participation_requests(
    db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[list[ParticipationRequestRead]]:
    return SuccessResponse(
        message=ParticipationRequestMessages.LIST_RETRIEVED,
        data=ParticipationRequestService(db).list_open(current_user),
    )


@router.post("/{deal_id}/accept", response_model=SuccessResponse[DealRead])
def accept_participation_request(
    deal_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[DealRead]:
    deal = ParticipationRequestService(db).accept(deal_id, current_user)
    return SuccessResponse(message=ParticipationRequestMessages.ACCEPTED, data=deal)


@router.post("/{deal_id}/decline", response_model=SuccessResponse[None])
def decline_participation_request(
    deal_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[None]:
    ParticipationRequestService(db).decline(deal_id, current_user)
    return SuccessResponse(message=ParticipationRequestMessages.DECLINED, data=None)
