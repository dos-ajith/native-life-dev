from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import CurrentActiveUserDep, DbSessionDep, PaginationDep
from app.core.messages import RatingReportMessages
from app.core.openapi_tags import ApiTag
from app.schemas.pagination import Page
from app.schemas.rating_report import (
    RatingReportCreate,
    ReceivedRatingListQuery,
    ReceivedRatingRead,
)
from app.schemas.response import SuccessResponse
from app.services.received_rating_service import ReceivedRatingService

router = APIRouter(prefix="/me/received-ratings", tags=[ApiTag.RECEIVED_RATINGS])


@router.get("", response_model=SuccessResponse[Page[ReceivedRatingRead]])
def list_received_ratings(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    query: Annotated[ReceivedRatingListQuery, Depends()],
    pagination: PaginationDep,
) -> SuccessResponse[Page[ReceivedRatingRead]]:
    items, total = ReceivedRatingService(db).list_page(current_user, query, pagination)
    return SuccessResponse(
        message=RatingReportMessages.RECEIVED_RETRIEVED,
        data=Page.create(items, total, pagination),
    )


@router.post(
    "/{rating_id}/report",
    response_model=SuccessResponse[ReceivedRatingRead],
    status_code=status.HTTP_201_CREATED,
)
def report_received_rating(
    rating_id: UUID,
    payload: RatingReportCreate,
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
) -> SuccessResponse[ReceivedRatingRead]:
    return SuccessResponse(
        message=RatingReportMessages.REPORTED,
        data=ReceivedRatingService(db).report(rating_id, payload, current_user),
    )
