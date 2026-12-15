from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.timezone import naive_app_now
from app.models.offer import OfferKind
from app.models.rating import RatingSubject
from app.repositories.operations_dashboard_repository import OperationsDashboardRepository
from app.repositories.rating_repository import RatingSummary
from app.schemas.operations_dashboard import (
    AcceptanceTimeRead,
    AverageRatingRead,
    EscalationKindCountRead,
    InstantCancellationsRead,
    OldestEscalationRead,
    OnlinePartnersRead,
    OpenEscalationsRead,
    OperationsDashboardRead,
    PartnerCashRead,
    PartnerOverLimitRead,
    VillageOnlinePartnersRead,
    WaitingDealsRead,
)
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService
from app.services.offer_service import RESPONSE_HISTORY_WINDOW

OLDEST_ESCALATIONS_SHOWN = 5
OVER_LIMIT_PARTNERS_SHOWN = 10
SECONDS_PER_MINUTE = 60
PERCENT = 100
ONE_DECIMAL = 1
NO_RATINGS = RatingSummary(count=0, average=None)


class OperationsDashboardService:
    def __init__(self, db: Session) -> None:
        self._dashboard = OperationsDashboardRepository(db)
        self._partner_settings = DeliveryPartnerSettingsService(db)

    def current(self, currency: str) -> OperationsDashboardRead:
        now = naive_app_now()
        since = now - RESPONSE_HISTORY_WINDOW
        settings = self._partner_settings.current()
        return OperationsDashboardRead(
            generated_at=now,
            health_period_days=RESPONSE_HISTORY_WINDOW.days,
            online_partners=self._online_partners(settings.oldest_online_location(now)),
            open_escalations=self._open_escalations(),
            partner_cash=self._partner_cash(settings.cash_in_hand_limit, currency),
            waiting_deals=self._waiting_deals(),
            acceptance_times=self._acceptance_times(since),
            instant_cancellations=self._instant_cancellations(since),
            average_ratings=self._average_ratings(),
        )

    def _online_partners(self, stale_before: datetime) -> OnlinePartnersRead:
        villages = self._dashboard.online_partners_by_village(stale_before)
        return OnlinePartnersRead(
            total=sum(village.count for village in villages),
            by_village=[
                VillageOnlinePartnersRead(
                    village_id=village.village_id,
                    village_name=village.village_name,
                    count=village.count,
                )
                for village in villages
            ],
        )

    def _open_escalations(self) -> OpenEscalationsRead:
        counts = self._dashboard.open_escalation_counts()
        return OpenEscalationsRead(
            total=sum(counts.values()),
            by_kind=[
                EscalationKindCountRead(kind=kind, count=counts.get(kind, 0)) for kind in OfferKind
            ],
            oldest=[
                OldestEscalationRead(
                    id=escalation.id,
                    kind=escalation.kind,
                    village_id=escalation.village_id,
                    village_name=escalation.village.name,
                    created_at=escalation.created_at,
                )
                for escalation in self._dashboard.oldest_open_escalations(OLDEST_ESCALATIONS_SHOWN)
            ],
        )

    def _partner_cash(self, cash_limit: Decimal, currency: str) -> PartnerCashRead:
        over_limit = self._dashboard.partners_over_cash_limit(cash_limit)
        return PartnerCashRead(
            currency=currency,
            platform_cash_outstanding=self._dashboard.platform_cash_total(),
            promoter_cash_outstanding=self._dashboard.promoter_cash_total(),
            cash_in_hand_limit=cash_limit,
            over_limit_count=len(over_limit),
            over_limit=[
                PartnerOverLimitRead(
                    partner_id=partner.user_id,
                    name=partner.name,
                    platform_cash_in_hand=partner.amount,
                )
                for partner in over_limit[:OVER_LIMIT_PARTNERS_SHOWN]
            ],
        )

    def _waiting_deals(self) -> WaitingDealsRead:
        pending = self._dashboard.pending_offer_counts()
        return WaitingDealsRead(
            for_business=pending.get(OfferKind.DEAL_PARTICIPATION, 0),
            for_promoter=pending.get(OfferKind.DEAL_PUBLICATION, 0),
        )

    def _acceptance_times(self, since: datetime) -> list[AcceptanceTimeRead]:
        times = self._dashboard.acceptance_times(since)
        reads = []
        for kind in OfferKind:
            time = times.get(kind)
            reads.append(
                AcceptanceTimeRead(
                    kind=kind,
                    accepted=time.accepted if time else 0,
                    average_minutes=round(time.average_seconds / SECONDS_PER_MINUTE, ONE_DECIMAL)
                    if time
                    else None,
                )
            )
        return reads

    def _instant_cancellations(self, since: datetime) -> InstantCancellationsRead:
        counts = self._dashboard.instant_cancellations(since)
        return InstantCancellationsRead(
            accepted=counts.accepted,
            cancelled_by_partner=counts.cancelled,
            rate_percent=round(counts.cancelled / counts.accepted * PERCENT, ONE_DECIMAL)
            if counts.accepted
            else None,
        )

    def _average_ratings(self) -> list[AverageRatingRead]:
        summaries = self._dashboard.rating_summaries()
        reads = []
        for subject in RatingSubject:
            summary = summaries.get(subject, NO_RATINGS)
            reads.append(
                AverageRatingRead(subject=subject, count=summary.count, average=summary.average)
            )
        return reads
