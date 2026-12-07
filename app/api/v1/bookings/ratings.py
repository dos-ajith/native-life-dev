from uuid import UUID

from fastapi import APIRouter, status

from app.api.deps import CurrentActiveUserDep, DbSessionDep
from app.core.messages import RatingMessages
from app.core.openapi_tags import ApiTag
from app.schemas.rating import RatingOption, RatingRead, RatingScore
from app.schemas.response import SuccessResponse
from app.services.booking_rating_service import BookingRatingService

router = APIRouter(prefix="/me/bookings/{booking_id}/ratings", tags=[ApiTag.BOOKINGS])


@router.get("", response_model=SuccessResponse[list[RatingOption]])
def list_booking_ratings(
    booking_id: UUID, db: DbSessionDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[list[RatingOption]]:
    options = BookingRatingService(db).options_for_booking(booking_id, current_user)
    return SuccessResponse(message=RatingMessages.LIST_RETRIEVED, data=options)


@router.post("", response_model=SuccessResponse[RatingRead], status_code=status.HTTP_201_CREATED)
def rate_booking(
    booking_id: UUID,
    payload: RatingScore,
    db: DbSessionDep,
    current_user: CurrentActiveUserDep,
) -> SuccessResponse[RatingRead]:
    rating = BookingRatingService(db).rate(booking_id, payload, current_user)
    return SuccessResponse(message=RatingMessages.CREATED, data=RatingRead.from_rating(rating))
