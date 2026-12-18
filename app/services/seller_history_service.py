import enum
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.deal import Deal
from app.models.rating import RatingSubject
from app.repositories.deal_repository import DealRepository
from app.repositories.rating_repository import RatingRepository

HISTORY_PERIOD = timedelta(days=90)
LOWEST_ACCEPTABLE_AVERAGE = Decimal(3)


class SellerHistory(enum.StrEnum):
    FIRST_DEAL = "first_deal"
    CLEAR = "clear"
    NEGATIVE = "negative"


class SellerHistoryService:
    def __init__(self, db: Session) -> None:
        self._deals = DealRepository(db)
        self._ratings = RatingRepository(db)

    def check(self, deal: Deal, now: datetime) -> SellerHistory:
        if not self._deals.seller_published_another(deal):
            return SellerHistory.FIRST_DEAL
        average = self._recent_average(deal, now - HISTORY_PERIOD)
        if average is not None and average < LOWEST_ACCEPTABLE_AVERAGE:
            return SellerHistory.NEGATIVE
        return SellerHistory.CLEAR

    def _recent_average(self, deal: Deal, since: datetime) -> Decimal | None:
        if deal.business_id is not None:
            return self._ratings.summary(RatingSubject.BUSINESS, deal.business_id, since).average
        return self._ratings.summary(RatingSubject.SELLER, deal.created_by, since).average
