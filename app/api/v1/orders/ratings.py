from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import CurrentActiveUserDep, DbSessionDep
from app.core.messages import RatingMessages
from app.core.openapi_tags import ApiTag
from app.schemas.rating import OrderRatingOption, RatingCreate, RatingRead
from app.schemas.response import SuccessResponse
from app.services.rating_service import RatingService

router = APIRouter(prefix="/me/orders/{order_id}/ratings", tags=[ApiTag.ORDERS])


@router.get("", response_model=SuccessResponse[list[OrderRatingOption]])
def list_order_ratings(
    order_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[list[OrderRatingOption]]:
    options = RatingService(db).options_for_order(order_id, current_user)
    return SuccessResponse(message=RatingMessages.LIST_RETRIEVED, data=options)


@router.post("", response_model=SuccessResponse[RatingRead], status_code=status.HTTP_201_CREATED)
def rate_order(
    order_id: UUID,
    payload: RatingCreate,
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
) -> SuccessResponse[RatingRead]:
    rating = RatingService(db).rate(order_id, payload, current_user)
    return SuccessResponse(message=RatingMessages.CREATED, data=RatingRead.from_rating(rating))
