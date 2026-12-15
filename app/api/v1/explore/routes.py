from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import CurrentActiveUserDep, DbSessionDep, PaginationDep
from app.core.messages import ExploreMessages
from app.core.openapi_tags import ApiTag
from app.models.rating import RatingSubject
from app.schemas.business import (
    BusinessDiscoveryQuery,
    BusinessPublicRead,
    BusinessSummaryRead,
)
from app.schemas.pagination import Page
from app.schemas.rating import RatingSummaryRead
from app.schemas.response import SuccessResponse
from app.services.business_image_service import BusinessImageService
from app.services.business_service import BusinessService
from app.services.rating_service import RatingService

router = APIRouter(prefix="/explore", tags=[ApiTag.EXPLORE])


@router.get("/businesses", response_model=SuccessResponse[Page[BusinessSummaryRead]])
def explore_businesses(
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
    params: PaginationDep,
    query: Annotated[BusinessDiscoveryQuery, Query()],
) -> SuccessResponse[Page[BusinessSummaryRead]]:
    items, total = BusinessService(db).search_nearby(query, params, current_user)
    page = Page[BusinessSummaryRead].create(items=items, total=total, params=params)
    return SuccessResponse(message=ExploreMessages.BUSINESSES_RETRIEVED, data=page)


@router.get("/businesses/{business_id}", response_model=SuccessResponse[BusinessPublicRead])
def get_explore_business(
    business_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[BusinessPublicRead]:
    business = BusinessService(db).get_listed(business_id)
    images = BusinessImageService(db).list_for_business(business)
    rating = RatingService(db).summary(RatingSubject.BUSINESS, business.id)
    return SuccessResponse(
        message=ExploreMessages.BUSINESS_RETRIEVED,
        data=BusinessPublicRead.from_business_with_images(
            business, images, RatingSummaryRead.model_validate(rating)
        ),
    )
