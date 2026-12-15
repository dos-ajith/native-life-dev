from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.models.offer import OfferKind
from app.models.rating import RatingSubject


class VillageOnlinePartnersRead(BaseModel):
    village_id: UUID | None
    village_name: str | None
    count: int


class OnlinePartnersRead(BaseModel):
    total: int
    by_village: list[VillageOnlinePartnersRead]


class EscalationKindCountRead(BaseModel):
    kind: OfferKind
    count: int


class OldestEscalationRead(BaseModel):
    id: UUID
    kind: OfferKind
    village_id: UUID
    village_name: str
    created_at: datetime


class OpenEscalationsRead(BaseModel):
    total: int
    by_kind: list[EscalationKindCountRead]
    oldest: list[OldestEscalationRead]


class PartnerOverLimitRead(BaseModel):
    partner_id: UUID
    name: str
    platform_cash_in_hand: Decimal


class PartnerCashRead(BaseModel):
    currency: str
    platform_cash_outstanding: Decimal
    promoter_cash_outstanding: Decimal
    cash_in_hand_limit: Decimal
    over_limit_count: int
    over_limit: list[PartnerOverLimitRead]


class WaitingDealsRead(BaseModel):
    for_business: int
    for_promoter: int


class AcceptanceTimeRead(BaseModel):
    kind: OfferKind
    accepted: int
    average_minutes: float | None


class InstantCancellationsRead(BaseModel):
    accepted: int
    cancelled_by_partner: int
    rate_percent: float | None


class AverageRatingRead(BaseModel):
    subject: RatingSubject
    count: int
    average: Decimal | None


class OperationsDashboardRead(BaseModel):
    generated_at: datetime
    health_period_days: int
    online_partners: OnlinePartnersRead
    open_escalations: OpenEscalationsRead
    partner_cash: PartnerCashRead
    waiting_deals: WaitingDealsRead
    acceptance_times: list[AcceptanceTimeRead]
    instant_cancellations: InstantCancellationsRead
    average_ratings: list[AverageRatingRead]
