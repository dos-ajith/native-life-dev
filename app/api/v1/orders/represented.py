from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import CurrentActiveUserDep, DbSessionDep, PaginationDep
from app.core.messages import DeliveryRequestMessages, OrderMessages
from app.core.openapi_tags import ApiTag
from app.schemas.delivery_request import DeliveryRequestRead
from app.schemas.order import OrderListQuery, RepresentedOrderRead
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.delivery_request_service import DeliveryRequestService
from app.services.represented_order_service import RepresentedOrderService

router = APIRouter(prefix="/me/represented-orders", tags=[ApiTag.REPRESENTED_ORDERS])


@router.get("", response_model=SuccessResponse[Page[RepresentedOrderRead]])
def list_represented_orders(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    params: PaginationDep,
    query: Annotated[OrderListQuery, Query()],
) -> SuccessResponse[Page[RepresentedOrderRead]]:
    orders, total = RepresentedOrderService(db).list_mine(current_user, query.status, params)
    return SuccessResponse(
        message=OrderMessages.REPRESENTED_LIST_RETRIEVED,
        data=Page[RepresentedOrderRead].create(items=orders, total=total, params=params),
    )


@router.get("/{order_id}", response_model=SuccessResponse[RepresentedOrderRead])
def get_represented_order(
    order_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[RepresentedOrderRead]:
    order = RepresentedOrderService(db).get_mine(order_id, current_user)
    return SuccessResponse(message=OrderMessages.REPRESENTED_RETRIEVED, data=order)


@router.post("/{order_id}/collection-otp", response_model=SuccessResponse[RepresentedOrderRead])
def renew_represented_collection_otp(
    order_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[RepresentedOrderRead]:
    order = RepresentedOrderService(db).renew_collection_otp(order_id, current_user)
    return SuccessResponse(message=OrderMessages.COLLECTION_OTP_RENEWED, data=order)


@router.get("/{order_id}/delivery", response_model=SuccessResponse[DeliveryRequestRead])
def get_represented_order_delivery(
    order_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[DeliveryRequestRead]:
    delivery = DeliveryRequestService(db).get_for_representative(order_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.RETRIEVED, data=delivery)
