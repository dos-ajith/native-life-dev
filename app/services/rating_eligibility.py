from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.messages import RatingMessages
from app.models.delivery_attempt import DeliveryAttempt
from app.models.order import Order, OrderStatus
from app.models.rating import RatingSubject, is_low_score
from app.repositories.business_repository import BusinessRepository
from app.repositories.delivery_attempt_repository import DeliveryAttemptRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository

FAILURE_SUBJECTS = (
    RatingSubject.PROMOTER,
    RatingSubject.DELIVERY_PARTNER,
    RatingSubject.BUSINESS,
    RatingSubject.SELLER,
)


@dataclass(frozen=True)
class RatingTarget:
    deal_id: UUID | None = None
    business_id: UUID | None = None
    user_id: UUID | None = None


@dataclass(frozen=True)
class RateableSubject:
    subject: RatingSubject
    target: RatingTarget
    low_only: bool


class RatingEligibility:
    def __init__(self, db: Session) -> None:
        self._attempts = DeliveryAttemptRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._businesses = BusinessRepository(db)

    def target_for(
        self, order: Order, subject: RatingSubject, score: int, rater_id: UUID
    ) -> RatingTarget:
        if order.status == OrderStatus.DELIVERED:
            partner_id = self._delivering_partner_id(order)
        else:
            partner_id = self._failed_partner_id(order, subject, score)
        target = self._target(order, subject, partner_id)
        if target is None:
            raise BusinessRuleError(RatingMessages.SUBJECT_NOT_ON_ORDER)
        if self._is_self(order, target, rater_id):
            raise BusinessRuleError(RatingMessages.SELF_RATING)
        return target

    def rateable_for(self, order: Order, rater_id: UUID) -> list[RateableSubject]:
        if order.status == OrderStatus.DELIVERED:
            partner_id = self._delivering_partner_id(order)
            return self._rateable(order, rater_id, tuple(RatingSubject), partner_id, False)
        attempt = self._failed_attempt(order)
        if attempt is None:
            return []
        partner_id = self._partner_or_none(order, attempt.courier_id)
        return self._rateable(order, rater_id, FAILURE_SUBJECTS, partner_id, True)

    def _rateable(
        self,
        order: Order,
        rater_id: UUID,
        subjects: tuple[RatingSubject, ...],
        partner_id: UUID | None,
        low_only: bool,
    ) -> list[RateableSubject]:
        rateable = []
        for subject in subjects:
            target = self._target(order, subject, partner_id)
            if target is not None and not self._is_self(order, target, rater_id):
                rateable.append(RateableSubject(subject, target, low_only))
        return rateable

    def _delivering_partner_id(self, order: Order) -> UUID | None:
        request = self._requests.delivered_for_order(order.id)
        return self._partner_or_none(order, request.delivered_by_id if request else None)

    def _failed_partner_id(self, order: Order, subject: RatingSubject, score: int) -> UUID | None:
        attempt = self._failed_attempt(order)
        if attempt is None:
            raise BusinessRuleError(RatingMessages.ORDER_NOT_RATEABLE)
        if subject == RatingSubject.DEAL:
            raise BusinessRuleError(RatingMessages.DEAL_NOT_RATEABLE_AFTER_FAILURE)
        if not is_low_score(score):
            raise BusinessRuleError(RatingMessages.ONLY_LOW_AFTER_FAILURE)
        return self._partner_or_none(order, attempt.courier_id)

    def _failed_attempt(self, order: Order) -> DeliveryAttempt | None:
        if order.status != OrderStatus.CANCELLED:
            return None
        return self._attempts.latest_for_order(order.id)

    @staticmethod
    def _partner_or_none(order: Order, courier_id: UUID | None) -> UUID | None:
        return None if courier_id == order.promoter_id else courier_id

    @staticmethod
    def _target(
        order: Order, subject: RatingSubject, partner_id: UUID | None
    ) -> RatingTarget | None:
        if subject == RatingSubject.DEAL and order.deal_id is not None:
            return RatingTarget(deal_id=order.deal_id)
        if subject == RatingSubject.BUSINESS and order.business_id is not None:
            return RatingTarget(business_id=order.business_id)
        if subject == RatingSubject.SELLER and order.business_id is None and order.deal:
            return RatingTarget(user_id=order.deal.created_by)
        if subject == RatingSubject.PROMOTER and order.promoter_id is not None:
            return RatingTarget(user_id=order.promoter_id)
        if subject == RatingSubject.DELIVERY_PARTNER and partner_id is not None:
            return RatingTarget(user_id=partner_id)
        return None

    def _is_self(self, order: Order, target: RatingTarget, rater_id: UUID) -> bool:
        if target.user_id == rater_id:
            return True
        if target.deal_id is not None and order.deal and order.deal.created_by == rater_id:
            return True
        if target.business_id is not None:
            business = self._businesses.get_by_id(target.business_id)
            return business is not None and business.owner_id == rater_id
        return False
