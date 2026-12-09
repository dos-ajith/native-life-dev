import mimetypes
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from fastapi.responses import FileResponse

from app.api.deps import CurrentActiveUserDep, DbSessionDep
from app.core.messages import DeliveryMessages, DeliveryRequestMessages
from app.core.openapi_tags import ApiTag
from app.schemas.delivery_request import (
    DeliveryRequestRead,
    DeliveryReRequest,
    EligibleRouteListQuery,
    EligibleRouteRead,
    InstantQuoteQuery,
    InstantQuoteRead,
    NearbyRouteListQuery,
    NearbyRouteRead,
    NearMissRouteListQuery,
    NearMissRouteRead,
)
from app.schemas.order import OrderRead
from app.schemas.response import SuccessResponse
from app.services.delivery_choice_service import DeliveryChoiceService
from app.services.delivery_proof_service import DeliveryProofService
from app.services.delivery_request_service import DeliveryRequestService
from app.services.eligible_route_service import EligibleRouteService

router = APIRouter(tags=[ApiTag.DELIVERY_CUSTOMER])


@router.get("/delivery/eligible-routes", response_model=SuccessResponse[list[EligibleRouteRead]])
def list_eligible_routes(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    query: Annotated[EligibleRouteListQuery, Query()],
) -> SuccessResponse[list[EligibleRouteRead]]:
    routes = EligibleRouteService(db).list_for(
        query.option, query.address_id, query.deal_id, current_user
    )
    return SuccessResponse(message=DeliveryMessages.ELIGIBLE_ROUTES_RETRIEVED, data=routes)


@router.get(
    "/delivery/eligible-routes/nearby", response_model=SuccessResponse[list[NearbyRouteRead]]
)
def list_nearby_routes(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    query: Annotated[NearbyRouteListQuery, Query()],
) -> SuccessResponse[list[NearbyRouteRead]]:
    routes = EligibleRouteService(db).list_near(query.option, query.latitude, query.longitude)
    return SuccessResponse(message=DeliveryMessages.NEARBY_ROUTES_RETRIEVED, data=routes)


@router.get(
    "/delivery/eligible-routes/near-misses",
    response_model=SuccessResponse[list[NearMissRouteRead]],
)
def list_near_miss_routes(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    query: Annotated[NearMissRouteListQuery, Query()],
) -> SuccessResponse[list[NearMissRouteRead]]:
    routes = EligibleRouteService(db).list_near_misses(query.option, query.address_id, current_user)
    return SuccessResponse(message=DeliveryMessages.NEAR_MISS_ROUTES_RETRIEVED, data=routes)


@router.get("/delivery/instant-quote", response_model=SuccessResponse[InstantQuoteRead])
def get_instant_delivery_quote(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    query: Annotated[InstantQuoteQuery, Query()],
) -> SuccessResponse[InstantQuoteRead]:
    quote = EligibleRouteService(db).instant_quote(query, current_user)
    return SuccessResponse(message=DeliveryMessages.INSTANT_QUOTE_RETRIEVED, data=quote)


@router.get("/me/orders/{order_id}/delivery", response_model=SuccessResponse[DeliveryRequestRead])
def get_my_order_delivery(
    order_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[DeliveryRequestRead]:
    delivery = DeliveryRequestService(db).get_for_order(order_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.RETRIEVED, data=delivery)


@router.post(
    "/me/orders/{order_id}/delivery/re-request",
    response_model=SuccessResponse[DeliveryRequestRead],
)
def re_request_my_order_delivery(
    order_id: UUID,
    payload: DeliveryReRequest,
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
) -> SuccessResponse[DeliveryRequestRead]:
    delivery = DeliveryRequestService(db).re_request(order_id, payload, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.RE_REQUESTED, data=delivery)


@router.post(
    "/me/orders/{order_id}/delivery/self-pickup", response_model=SuccessResponse[OrderRead]
)
def choose_self_pickup_for_my_order(
    order_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[OrderRead]:
    order = DeliveryChoiceService(db).switch_to_self_pickup(order_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.SELF_PICKUP_CHOSEN, data=order)


@router.get("/me/orders/{order_id}/delivery/proof")
def get_my_order_delivery_proof(
    order_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> FileResponse:
    path = DeliveryProofService(db).path_for_customer(order_id, current_user)
    return FileResponse(path, media_type=mimetypes.guess_type(path)[0])


@router.get("/me/orders/{order_id}/delivery/attempts/{attempt_id}/photo")
def get_my_order_attempt_photo(
    order_id: UUID, attempt_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> FileResponse:
    path = DeliveryProofService(db).attempt_photo_for_customer(order_id, attempt_id, current_user)
    return FileResponse(path, media_type=mimetypes.guess_type(path)[0])
