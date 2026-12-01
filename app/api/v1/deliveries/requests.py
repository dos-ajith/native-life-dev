import mimetypes
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, status
from fastapi.responses import FileResponse

from app.api.deps import DbSessionDep, PaginationDep
from app.api.v1.deliveries.permissions import VerifiedPromoterDep
from app.core.messages import DeliveryRequestMessages
from app.core.openapi_tags import ApiTag
from app.schemas.delivery_cash import (
    CashCollectedQuery,
    CashCollectedRead,
    CashHandoverCreate,
    CashHandoverListQuery,
    CashHandoverRead,
    CashInHandRead,
)
from app.schemas.delivery_request import (
    DeliveryRequestAccept,
    DeliveryRequestListQuery,
    DeliveryRequestRead,
    DeliveryStopRead,
    DeliveryStopsQuery,
)
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.delivery_cash_handover_service import DeliveryCashHandoverService
from app.services.delivery_cash_service import DeliveryCashService
from app.services.delivery_proof_service import DeliveryProofService
from app.services.delivery_request_service import DeliveryRequestService
from app.services.route_stops_service import RouteStopsService

router = APIRouter(tags=[ApiTag.DELIVERY_REQUESTS])


@router.get("/me/delivery-requests", response_model=SuccessResponse[list[DeliveryRequestRead]])
def list_my_delivery_requests(
    db: DbSessionDep,
    current_user: VerifiedPromoterDep,
    query: Annotated[DeliveryRequestListQuery, Query()],
) -> SuccessResponse[list[DeliveryRequestRead]]:
    requests = DeliveryRequestService(db).list_for_promoter(query.status, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.LIST_RETRIEVED, data=requests)


@router.post(
    "/me/delivery-requests/{request_id}/accept",
    response_model=SuccessResponse[DeliveryRequestRead],
)
def accept_delivery_request(
    request_id: UUID,
    payload: DeliveryRequestAccept,
    db: DbSessionDep,
    current_user: VerifiedPromoterDep,
) -> SuccessResponse[DeliveryRequestRead]:
    accepted = DeliveryRequestService(db).accept(request_id, payload, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.ACCEPTED, data=accepted)


@router.post(
    "/me/delivery-requests/{request_id}/reject",
    response_model=SuccessResponse[DeliveryRequestRead],
)
def reject_delivery_request(
    request_id: UUID, db: DbSessionDep, current_user: VerifiedPromoterDep
) -> SuccessResponse[DeliveryRequestRead]:
    rejected = DeliveryRequestService(db).reject(request_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.REJECTED, data=rejected)


@router.get(
    "/me/delivery-routes/{route_id}/stops",
    response_model=SuccessResponse[list[DeliveryStopRead]],
)
def list_route_stops(
    route_id: UUID,
    db: DbSessionDep,
    current_user: VerifiedPromoterDep,
    query: Annotated[DeliveryStopsQuery, Query()],
) -> SuccessResponse[list[DeliveryStopRead]]:
    stops = RouteStopsService(db).for_promoter(route_id, query.delivery_date, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.STOPS_RETRIEVED, data=stops)


@router.get("/me/delivery-requests/{request_id}/proof")
def get_delivery_request_proof(
    request_id: UUID, db: DbSessionDep, current_user: VerifiedPromoterDep
) -> FileResponse:
    path = DeliveryProofService(db).path_for_promoter(request_id, current_user)
    return FileResponse(path, media_type=mimetypes.guess_type(path)[0])


@router.get("/me/delivery-requests/{request_id}/attempts/{attempt_id}/photo")
def get_delivery_attempt_photo(
    request_id: UUID, attempt_id: UUID, db: DbSessionDep, current_user: VerifiedPromoterDep
) -> FileResponse:
    path = DeliveryProofService(db).attempt_photo_for_promoter(request_id, attempt_id, current_user)
    return FileResponse(path, media_type=mimetypes.guess_type(path)[0])


@router.get("/me/delivery-cash", response_model=SuccessResponse[CashCollectedRead])
def get_team_cash_collected(
    db: DbSessionDep,
    current_user: VerifiedPromoterDep,
    query: Annotated[CashCollectedQuery, Query()],
) -> SuccessResponse[CashCollectedRead]:
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_RETRIEVED,
        data=DeliveryCashService(db).for_promoter(current_user, query.period()),
    )


@router.get("/me/delivery-cash/in-hand", response_model=SuccessResponse[CashInHandRead])
def get_team_cash_in_hand(
    db: DbSessionDep, current_user: VerifiedPromoterDep
) -> SuccessResponse[CashInHandRead]:
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_IN_HAND_RETRIEVED,
        data=DeliveryCashService(db).in_hand_for_promoter(current_user),
    )


@router.post(
    "/me/delivery-cash/handovers",
    response_model=SuccessResponse[CashHandoverRead],
    status_code=status.HTTP_201_CREATED,
)
def receive_courier_cash(
    payload: CashHandoverCreate, db: DbSessionDep, current_user: VerifiedPromoterDep
) -> SuccessResponse[CashHandoverRead]:
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_HANDOVER_RECORDED,
        data=DeliveryCashHandoverService(db).receive(payload, current_user),
    )


@router.get("/me/delivery-cash/handovers", response_model=SuccessResponse[Page[CashHandoverRead]])
def list_team_cash_handovers(
    db: DbSessionDep,
    current_user: VerifiedPromoterDep,
    params: PaginationDep,
    query: Annotated[CashHandoverListQuery, Query()],
) -> SuccessResponse[Page[CashHandoverRead]]:
    items, total = DeliveryCashHandoverService(db).list_for_promoter(current_user, query, params)
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_HANDOVERS_RETRIEVED,
        data=Page[CashHandoverRead].create(items=items, total=total, params=params),
    )
