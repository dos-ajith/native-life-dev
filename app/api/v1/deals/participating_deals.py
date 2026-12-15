from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import CurrentActiveUserDep, DbSessionDep, PaginationDep
from app.core.messages import (
    DeliveryRequestMessages,
    OrderMessages,
    ParticipatingDealMessages,
)
from app.core.openapi_tags import ApiTag
from app.schemas.deal import DealListQuery, DealRead
from app.schemas.order import (
    CollectionOtpConfirm,
    HostedOrderRead,
    OrderListQuery,
    PickupCodeConfirm,
)
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.hosted_order_service import HostedOrderService
from app.services.participating_deal_service import ParticipatingDealService

router = APIRouter(prefix="/me/participating-deals", tags=[ApiTag.DEAL_PARTICIPATION_REQUESTS])


@router.get("", response_model=SuccessResponse[Page[DealRead]])
def list_my_participating_deals(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    params: PaginationDep,
    query: Annotated[DealListQuery, Query()],
) -> SuccessResponse[Page[DealRead]]:
    deals, total = ParticipatingDealService(db).list_mine(current_user, query.status, params)
    return SuccessResponse(
        message=ParticipatingDealMessages.LIST_RETRIEVED,
        data=Page[DealRead].create(items=deals, total=total, params=params),
    )


@router.post("/{deal_id}/stock-received", response_model=SuccessResponse[DealRead])
def record_stock_received(
    deal_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[DealRead]:
    deal = ParticipatingDealService(db).record_stock_received(deal_id, current_user)
    return SuccessResponse(message=ParticipatingDealMessages.STOCK_RECEIVED, data=deal)


@router.get("/{deal_id}/orders", response_model=SuccessResponse[Page[HostedOrderRead]])
def list_hosted_orders(
    deal_id: UUID,
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    params: PaginationDep,
    query: Annotated[OrderListQuery, Query()],
) -> SuccessResponse[Page[HostedOrderRead]]:
    orders, total = HostedOrderService(db).list_orders(deal_id, query.status, params, current_user)
    return SuccessResponse(
        message=OrderMessages.LIST_RETRIEVED,
        data=Page[HostedOrderRead].create(items=orders, total=total, params=params),
    )


@router.get("/{deal_id}/orders/{order_id}", response_model=SuccessResponse[HostedOrderRead])
def get_hosted_order(
    deal_id: UUID, order_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[HostedOrderRead]:
    order = HostedOrderService(db).get(deal_id, order_id, current_user)
    return SuccessResponse(message=OrderMessages.RETRIEVED, data=order)


@router.post("/{deal_id}/orders/{order_id}/pickup", response_model=SuccessResponse[HostedOrderRead])
def confirm_hosted_order_pickup(
    deal_id: UUID,
    order_id: UUID,
    payload: PickupCodeConfirm,
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
) -> SuccessResponse[HostedOrderRead]:
    order = HostedOrderService(db).confirm_pickup(deal_id, order_id, payload, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.PICKUP_CONFIRMED, data=order)


@router.post(
    "/{deal_id}/orders/{order_id}/collect", response_model=SuccessResponse[HostedOrderRead]
)
def collect_hosted_order(
    deal_id: UUID,
    order_id: UUID,
    payload: CollectionOtpConfirm,
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
) -> SuccessResponse[HostedOrderRead]:
    order = HostedOrderService(db).collect(deal_id, order_id, payload, current_user)
    return SuccessResponse(message=OrderMessages.COLLECTED, data=order)
