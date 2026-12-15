from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import DeliveryRequestMessages, DeliveryRouteRunMessages, OfferMessages
from app.core.timezone import naive_app_now
from app.models.delivery_route_run import DeliveryRouteRun, RouteRunStatus
from app.models.notification import NotificationType
from app.models.offer import Offer
from app.models.user import User
from app.repositories.delivery_partner_repository import DeliveryPartnerRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.offer_repository import OfferRepository
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.schemas.courier import CourierRunOfferRead
from app.schemas.delivery_route import GeoPoint
from app.services.activity_log_service import ActivityLogService
from app.services.distance import rounded_km
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferService
from app.services.route_run_search import ENTITY_TYPE, KIND, RouteRunSearch


class RouteRunOfferService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._runs = DeliveryRouteRunRepository(db)
        self._routes = DeliveryRouteRepository(db)
        self._requests = DeliveryRequestRepository(db)
        self._offer_rows = OfferRepository(db)
        self._availability = PartnerAvailabilityRepository(db)
        self._partners = DeliveryPartnerRepository(db)
        self._offers = OfferService(db)
        self._search = RouteRunSearch(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_offers(self, actor: User) -> list[CourierRunOfferRead]:
        offers = self._offer_rows.list_pending_for_candidate(KIND, actor.id, naive_app_now())
        reads = (self._offer_read(offer) for offer in offers)
        return [read for read in reads if read is not None]

    def accept(self, run_id: UUID, actor: User) -> DeliveryRouteRun:
        self._availability.lock_offering()
        run = self._runs.get(run_id, for_update=True)
        if (
            run is None
            or run.status != RouteRunStatus.OFFERING
            or self._partners.get(actor.id) is None
        ):
            self._db.rollback()
            raise ConflictError(OfferMessages.NOT_OPEN)
        if self._availability.is_on_a_job(actor.id):
            self._db.rollback()
            raise ConflictError(DeliveryRequestMessages.JOB_IN_PROGRESS)
        availability = self._availability.get_by_user(actor.id)
        if availability is None or availability.vehicle_id is None:
            self._db.rollback()
            raise BusinessRuleError(DeliveryRouteRunMessages.VEHICLE_REQUIRED)
        run.courier_id = actor.id
        run.vehicle_id = availability.vehicle_id
        run.status = RouteRunStatus.ASSIGNED
        self._offers.accept(KIND, run.id, actor)
        self._log(actor, ActivityAction.DELIVERY_ROUTE_RUN_ACCEPTED, run)
        route = self._routes.get_by_id(run.route_id)
        if route is not None:
            self._notifications.notify_route_courier_change(
                route.user_id,
                actor.id,
                NotificationType.DELIVERY_RUN_ACCEPTED,
                route.id,
                route.name,
            )
        return run

    def reject(self, run_id: UUID, actor: User) -> None:
        self._search.decline(run_id, actor)

    def retry(self, route_id: UUID, actor: User) -> DeliveryRouteRun:
        route = self._routes.get_by_id(route_id)
        if route is None or route.user_id != actor.id:
            raise NotFoundError(DeliveryRouteRunMessages.RUN_NOT_FOUND)
        return self._restart(self._runs.open_for_route(route_id, for_update=True), actor)

    def retry_for_admin(
        self, run_id: UUID, admin: User, picked_id: UUID | None
    ) -> DeliveryRouteRun:
        return self._restart(self._runs.get(run_id, for_update=True), admin, picked_id)

    def _restart(
        self, run: DeliveryRouteRun | None, actor: User, picked_id: UUID | None = None
    ) -> DeliveryRouteRun:
        if run is None or run.status != RouteRunStatus.UNASSIGNED:
            self._db.rollback()
            raise ConflictError(DeliveryRouteRunMessages.NOT_UNASSIGNED)
        run.status = RouteRunStatus.OFFERING
        self._db.commit()
        self._log(actor, ActivityAction.DELIVERY_ROUTE_RUN_RETRIED, run)
        self._search.start(run, actor, picked_id)
        return run

    def _offer_read(self, offer: Offer) -> CourierRunOfferRead | None:
        run = self._runs.get(offer.subject_id)
        route = self._routes.get_by_id(run.route_id) if run is not None else None
        if run is None or route is None:
            return None
        return CourierRunOfferRead(
            run_id=run.id,
            route_id=route.id,
            route_name=route.name,
            village_name=route.village.name,
            run_date=run.run_date,
            start=GeoPoint(latitude=route.start_latitude, longitude=route.start_longitude),
            end=GeoPoint(latitude=route.end_latitude, longitude=route.end_longitude),
            stop_count=len(self._requests.list_accepted_stops(route.id, run.run_date)),
            distance_km=rounded_km(self._routes.length_km(route.id)),
            offered_at=offer.offered_at,
            expires_at=offer.expires_at,
        )

    def _log(self, actor: User, action: str, run: DeliveryRouteRun) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=run.id,
            metadata={"route_id": str(run.route_id), "run_date": run.run_date.isoformat()},
        )
