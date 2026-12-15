from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import OrderMessages, RatingMessages
from app.models.order import Order
from app.models.rating import Rating, RatingSubject, is_low_score
from app.models.user import User
from app.repositories.business_repository import BusinessRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.rating_repository import RatingRepository, RatingSummary
from app.repositories.user_repository import UserRepository
from app.schemas.rating import RatingCreate, RatingOption, RatingRead
from app.services.activity_log_service import ActivityLogService
from app.services.rating_eligibility import RatingEligibility, RatingTarget

ENTITY_TYPE = "rating"


def target_id_of(rating: Rating) -> UUID:
    target_id = rating.deal_id or rating.business_id or rating.user_id
    assert target_id is not None
    return target_id


class RatingService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._ratings = RatingRepository(db)
        self._orders = OrderRepository(db)
        self._eligibility = RatingEligibility(db)
        self._activity_logs = ActivityLogService(db)
        self._businesses = BusinessRepository(db)
        self._users = UserRepository(db)

    def options_for_order(self, order_id: UUID, actor: User) -> list[RatingOption]:
        order = self._my_order(order_id, actor)
        given = {rating.subject_type: rating for rating in self._ratings.list_for_order(order.id)}
        options = []
        for rateable in self._eligibility.rateable_for(order, actor.id):
            target_id, target_name = self._describe(order, rateable.target)
            rating = given.get(rateable.subject)
            options.append(
                RatingOption(
                    subject_type=rateable.subject,
                    target_id=target_id,
                    target_name=target_name,
                    low_only=rateable.low_only,
                    rating=RatingRead.from_rating(rating) if rating else None,
                )
            )
        return options

    def rate(self, order_id: UUID, payload: RatingCreate, actor: User) -> Rating:
        order = self._my_order(order_id, actor)
        if is_low_score(payload.score) and payload.comment is None:
            raise BusinessRuleError(RatingMessages.REASON_REQUIRED)
        target = self._eligibility.target_for(order, payload.subject_type, payload.score, actor.id)
        if self._ratings.exists_for_order(order.id, payload.subject_type):
            raise ConflictError(RatingMessages.ALREADY_RATED)
        try:
            rating = self._ratings.add(
                Rating(
                    order_id=order.id,
                    rater_id=actor.id,
                    subject_type=payload.subject_type,
                    deal_id=target.deal_id,
                    business_id=target.business_id,
                    user_id=target.user_id,
                    score=payload.score,
                    comment=payload.comment,
                )
            )
            self._db.commit()
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(RatingMessages.ALREADY_RATED) from exc
        self._log(
            actor,
            ActivityAction.RATING_CREATED,
            rating,
            {"order_id": str(order.id), "score": rating.score},
        )
        return rating

    def summary(self, subject: RatingSubject, target_id: UUID) -> RatingSummary:
        return self._ratings.summary(subject, target_id)

    def _my_order(self, order_id: UUID, actor: User) -> Order:
        order = self._orders.get(order_id)
        if order is None or order.customer_id != actor.id:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        return order

    def _describe(self, order: Order, target: RatingTarget) -> tuple[UUID, str]:
        if target.deal_id is not None:
            return target.deal_id, order.deal.name if order.deal else ""
        if target.business_id is not None:
            business = self._businesses.get_by_id(target.business_id)
            return target.business_id, business.name if business else ""
        assert target.user_id is not None
        user = self._users.get_by_id_including_deleted(target.user_id)
        return target.user_id, f"{user.first_name} {user.last_name}".strip() if user else ""

    def _log(
        self,
        actor: User,
        action: str,
        rating: Rating,
        extra: dict[str, str | int] | None = None,
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=rating.id,
            metadata={"subject_type": rating.subject_type.value, **(extra or {})},
        )
