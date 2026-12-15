from datetime import timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError
from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import DeliveryRouteRun, RouteRunStatus
from app.models.notification import NotificationType
from app.models.offer import Offer, OfferKind
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.services.activity_log_service import ActivityLogService
from app.services.delivery_partner_eligibility_service import DeliveryPartnerEligibilityService
from app.services.delivery_partner_ranking_service import DeliveryPartnerRankingService
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService
from app.services.escalation_service import EscalationService
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferCandidate, OfferService, picked_first

KIND = OfferKind.ROUTE_RUN
ENTITY_TYPE = "delivery_route_run"


class RouteRunSearch:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._db = db
        self._runs = DeliveryRouteRunRepository(db)
        self._routes = DeliveryRouteRepository(db)
        self._availability = PartnerAvailabilityRepository(db)
        self._eligibility = DeliveryPartnerEligibilityService(db)
        self._ranking = DeliveryPartnerRankingService(db)
        self._settings = DeliveryPartnerSettingsService(db)
        self._offers = OfferService(db)
        self._escalations = EscalationService(db)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def ranked_candidates(self, subject_id: UUID) -> list[OfferCandidate]:
        self._availability.lock_offering()
        run = self._runs.get(subject_id)
        if run is None or run.status != RouteRunStatus.OFFERING:
            return []
        route = self._routes.get_by_id(run.route_id)
        if route is None:
            return []
        return self.candidates_for(route)

    def candidates_for(self, route: DeliveryRoute) -> list[OfferCandidate]:
        distances = self._eligibility.route_run_distances_km(route)
        return [
            OfferCandidate(candidate.id, distance_km=candidate.distance_km)
            for candidate in self._ranking.rank(distances, {})
        ]

    def window(self) -> timedelta:
        return timedelta(minutes=self._settings.current().offer_timeout_minutes)

    def start(
        self, run: DeliveryRouteRun, actor: User | None, picked_id: UUID | None = None
    ) -> None:
        candidates = picked_first(self.ranked_candidates(run.id), picked_id)
        offer = self._offers.start(KIND, run.id, candidates, self.window(), actor)
        self._follow_up(run.id, offer)

    def decline(self, run_id: UUID, actor: User) -> None:
        following = self._offers.reject(
            KIND, run_id, self.ranked_candidates(run_id), self.window(), actor
        )
        self._follow_up(run_id, following)

    def pass_on(self, run_id: UUID, partner_id: UUID, admin: User) -> None:
        try:
            following = self._offers.pass_on(
                KIND, run_id, partner_id, self.ranked_candidates(run_id), self.window(), admin
            )
        except ConflictError:
            return
        self._follow_up(run_id, following)

    def withdraw(self, run_id: UUID, actor: User | None) -> None:
        self._offers.withdraw(KIND, run_id, actor)

    def offered(self, offer: Offer) -> None:
        run = self._runs.get(offer.subject_id)
        route = self._routes.get_by_id(run.route_id) if run is not None else None
        if route is None:
            return
        self._notifications.notify_route_courier_change(
            offer.candidate_id, None, NotificationType.DELIVERY_RUN_OFFERED, route.id, route.name
        )

    def exhausted(self, subject_id: UUID) -> None:
        run = self._runs.get(subject_id, for_update=True)
        if run is None or run.status != RouteRunStatus.OFFERING:
            self._db.rollback()
            return
        route = self._routes.get_by_id(run.route_id)
        run.status = RouteRunStatus.UNASSIGNED
        self._db.commit()
        self._activity_logs.log(
            actor=None,
            action=ActivityAction.DELIVERY_ROUTE_RUN_UNASSIGNED,
            entity_type=ENTITY_TYPE,
            entity_id=run.id,
        )
        if route is not None:
            self._notifications.notify_route_courier_change(
                route.user_id,
                None,
                NotificationType.DELIVERY_RUN_NOT_ACCEPTED,
                route.id,
                route.name,
            )
            self._escalations.raise_for_route_run(run.id, route)

    def _follow_up(self, run_id: UUID, offer: Offer | None) -> None:
        if offer is None:
            self.exhausted(run_id)
        else:
            self.offered(offer)
