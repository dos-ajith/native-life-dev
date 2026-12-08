from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import CurrentActiveUserDep, DbSessionDep, PaginationDep
from app.api.v1.deals.permissions import DealAcceptorDep
from app.core.messages import DealMessages
from app.core.openapi_tags import ApiTag
from app.models.deal import DealStatus
from app.schemas.deal import (
    DealInvitationRead,
    DealListQuery,
    DealRead,
    DealRouteDeliveryUpdate,
)
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.deal_acceptance_service import DealAcceptanceService
from app.services.deal_review_service import DealReviewService

router = APIRouter(prefix="/deals", tags=[ApiTag.DEAL_ACCEPTANCE])
me_router = APIRouter(prefix="/me/deal-invitations", tags=[ApiTag.DEAL_ACCEPTANCE])
accepted_router = APIRouter(prefix="/me/accepted-deals", tags=[ApiTag.DEAL_ACCEPTANCE])


@me_router.get("", response_model=SuccessResponse[Page[DealInvitationRead]])
def list_my_deal_invitations(
    db: DbSessionDep, current_user: DealAcceptorDep, params: PaginationDep
) -> SuccessResponse[Page[DealInvitationRead]]:
    invitations, total = DealAcceptanceService(db).list_open(current_user, params)
    return SuccessResponse(
        message=DealMessages.INVITATIONS_RETRIEVED,
        data=Page[DealInvitationRead].create(items=invitations, total=total, params=params),
    )


@accepted_router.get("", response_model=SuccessResponse[Page[DealRead]])
def list_my_accepted_deals(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    params: PaginationDep,
    query: Annotated[DealListQuery, Query()],
) -> SuccessResponse[Page[DealRead]]:
    deals, total = DealAcceptanceService(db).list_accepted(current_user, query.status, params)
    return SuccessResponse(
        message=DealMessages.ACCEPTED_LIST_RETRIEVED,
        data=Page[DealRead].create(items=deals, total=total, params=params),
    )


@router.post("/{deal_id}/accept", response_model=SuccessResponse[DealRead])
def accept_deal(
    deal_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[DealRead]:
    deal = DealAcceptanceService(db).accept(deal_id, current_user)
    message = (
        DealMessages.ACCEPTED_FOR_REVIEW
        if deal.status == DealStatus.IN_REVIEW
        else DealMessages.ACCEPTED
    )
    return SuccessResponse(message=message, data=deal)


@router.put("/{deal_id}/route-delivery", response_model=SuccessResponse[DealRead])
def set_deal_route_delivery(
    deal_id: UUID,
    payload: DealRouteDeliveryUpdate,
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
) -> SuccessResponse[DealRead]:
    deal = DealReviewService(db).set_route_delivery(deal_id, payload.enabled, current_user)
    return SuccessResponse(message=DealMessages.ROUTE_DELIVERY_UPDATED, data=deal)


@router.post("/{deal_id}/publish", response_model=SuccessResponse[DealRead])
def publish_reviewed_deal(
    deal_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[DealRead]:
    deal = DealReviewService(db).publish(deal_id, current_user)
    return SuccessResponse(message=DealMessages.PUBLISHED, data=deal)


@router.post("/{deal_id}/decline", response_model=SuccessResponse[None])
def decline_deal(
    deal_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[None]:
    DealAcceptanceService(db).decline(deal_id, current_user)
    return SuccessResponse(message=DealMessages.DECLINED, data=None)
