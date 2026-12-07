from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import BookingMessages, RatingMessages
from app.models.booking import Booking, BookingStatus
from app.models.business import Business
from app.models.rating import Rating, RatingSubject, is_low_score
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.business_repository import BusinessRepository
from app.repositories.rating_repository import RatingRepository
from app.schemas.rating import RatingOption, RatingRead, RatingScore
from app.services.activity_log_service import ActivityLogService

ENTITY_TYPE = "rating"


class BookingRatingService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._ratings = RatingRepository(db)
        self._bookings = BookingRepository(db)
        self._businesses = BusinessRepository(db)
        self._activity_logs = ActivityLogService(db)

    def options_for_booking(self, booking_id: UUID, actor: User) -> list[RatingOption]:
        booking = self._my_booking(booking_id, actor)
        business = self._businesses.get_by_id(booking.business_id)
        if booking.status != BookingStatus.COMPLETED or self._owns(business, actor):
            return []
        rating = self._ratings.get_for_booking(booking.id)
        return [
            RatingOption(
                subject_type=RatingSubject.BUSINESS,
                target_id=booking.business_id,
                target_name=business.name if business else "",
                low_only=False,
                rating=RatingRead.from_rating(rating) if rating else None,
            )
        ]

    def rate(self, booking_id: UUID, payload: RatingScore, actor: User) -> Rating:
        booking = self._my_booking(booking_id, actor)
        if booking.status != BookingStatus.COMPLETED:
            raise BusinessRuleError(RatingMessages.BOOKING_NOT_RATEABLE)
        if is_low_score(payload.score) and payload.comment is None:
            raise BusinessRuleError(RatingMessages.REASON_REQUIRED)
        if self._owns(self._businesses.get_by_id(booking.business_id), actor):
            raise BusinessRuleError(RatingMessages.SELF_RATING)
        if self._ratings.get_for_booking(booking.id) is not None:
            raise ConflictError(RatingMessages.BOOKING_ALREADY_RATED)
        try:
            rating = self._ratings.add(
                Rating(
                    booking_id=booking.id,
                    rater_id=actor.id,
                    subject_type=RatingSubject.BUSINESS,
                    business_id=booking.business_id,
                    score=payload.score,
                    comment=payload.comment,
                )
            )
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(RatingMessages.BOOKING_ALREADY_RATED) from exc
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.RATING_CREATED,
            entity_type=ENTITY_TYPE,
            entity_id=rating.id,
            metadata={
                "subject_type": rating.subject_type.value,
                "booking_id": str(booking.id),
                "score": rating.score,
            },
        )
        return rating

    def _my_booking(self, booking_id: UUID, actor: User) -> Booking:
        booking = self._bookings.get(booking_id)
        if booking is None or booking.customer_id != actor.id:
            raise NotFoundError(BookingMessages.NOT_FOUND)
        return booking

    @staticmethod
    def _owns(business: Business | None, actor: User) -> bool:
        return business is not None and business.owner_id == actor.id
