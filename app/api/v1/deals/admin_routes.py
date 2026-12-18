from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import DbSessionDep, PaginationDep
from app.api.v1.deals.permissions import DealAdminViewDep, HeldDealReviewerDep
from app.core.messages import DealMessages
from app.core.openapi_tags import ApiTag
from app.schemas.deal import AdminDealListQuery, DealRead
from app.schemas.deal_hold import HeldDealRejection
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.deal_admin_service import DealAdminService
from app.services.held_deal_review_service import HeldDealReviewService

router = APIRouter(prefix="/admin/deals", tags=[ApiTag.ADMIN_DEALS])


@router.get("", response_model=SuccessResponse[Page[DealRead]])
def list_deals_as_admin(
    db: DbSessionDep,
    admin: DealAdminViewDep,
    params: PaginationDep,
    filters: Annotated[AdminDealListQuery, Query()],
) -> SuccessResponse[Page[DealRead]]:
    deals, total = DealAdminService(db).list_all(admin, filters.status, filters.search, params)
    return SuccessResponse(
        message=DealMessages.ADMIN_LIST_RETRIEVED,
        data=Page[DealRead].create(items=deals, total=total, params=params),
    )


@router.post("/{deal_id}/review/publish", response_model=SuccessResponse[DealRead])
def publish_held_deal(
    deal_id: UUID, db: DbSessionDep, reviewer: HeldDealReviewerDep
) -> SuccessResponse[DealRead]:
    deal = HeldDealReviewService(db).publish(deal_id, reviewer)
    return SuccessResponse(message=DealMessages.REVIEW_PUBLISHED, data=deal)


@router.post("/{deal_id}/review/reject", response_model=SuccessResponse[DealRead])
def reject_held_deal(
    deal_id: UUID, payload: HeldDealRejection, db: DbSessionDep, reviewer: HeldDealReviewerDep
) -> SuccessResponse[DealRead]:
    deal = HeldDealReviewService(db).reject(deal_id, reviewer, payload.reason)
    return SuccessResponse(message=DealMessages.REVIEW_REJECTED, data=deal)
