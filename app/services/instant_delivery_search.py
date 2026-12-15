from collections.abc import Collection
from datetime import timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError
from app.core.timezone import naive_app_now
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.notification import NotificationType
from app.models.offer import Offer, OfferKind
from app.models.order import DeliveryOption, Order
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.business_repository import BusinessRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.services.activity_log_service import ActivityLogService
from app.services.delivery_partner_eligibility_service import DeliveryPartnerEligibilityService
from app.services.delivery_partner_ranking_service import DeliveryPartnerRankingService
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService
from app.services.escalation_service import EscalationService
from app.services.notification_service import NotificationService
from app.services.offer_service import (
    RESPONSE_HISTORY_WINDOW,
    OfferCandidate,
    OfferService,
    picked_first,
)
from app.services.pickup_point import PickupPoint, order_pickup
from app.services.ranking import ResponseHistory

KIND = OfferKind.INSTANT_DELIVERY
ENTITY_TYPE = "delivery_request"


class InstantDeliverySearch:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._db = db
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._businesses = BusinessRepository(db)
        self._availability = PartnerAvailabilityRepository(db)
        self._eligibility = DeliveryPartnerEligibilityService(db)
        self._ranking = DeliveryPartnerRankingService(db)
        self._settings = DeliveryPartnerSettingsService(db)
        self._offers = OfferService(db)
        self._escalations = EscalationService(db)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def pickup_for(self, order: Order) -> PickupPoint | None:
        business = (
            self._businesses.get_by_id(order.business_id)
            if order.deal_id is None and order.business_id is not None
            else None
        )
        return order_pickup(order, business)

    def ranked_candidates(self, subject_id: UUID) -> list[OfferCandidate]:
        self._availability.lock_offering()
        request = self._requests.get(subject_id)
        order = self._orders.get(request.order_id) if request is not None else None
        if request is None or order is None or request.status != DeliveryRequestStatus.REQUESTED:
            return []
        return self.candidates_for(order)

    def candidates_for(self, order: Order) -> list[OfferCandidate]:
        pickup = self.pickup_for(order)
        if pickup is None:
            return []
        involved = self._involved_user_ids(order)
        distances = {
            partner_id: distance
            for partner_id, distance in self._eligibility.instant_distances_km(
                pickup.latitude, pickup.longitude
            ).items()
            if partner_id not in involved
        }
        ranked = self._ranking.rank(distances, self._cancellation_histories(distances.keys()))
        return [
            OfferCandidate(candidate.id, distance_km=candidate.distance_km) for candidate in ranked
        ]

    def can_offer_to(self, order: Order, partner_id: UUID) -> bool:
        pickup = self.pickup_for(order)
        if pickup is None or partner_id in self._involved_user_ids(order):
            return False
        return partner_id in self._eligibility.instant_distances_km(
            pickup.latitude, pickup.longitude
        )

    def window(self) -> timedelta:
        return timedelta(minutes=self._settings.current().offer_timeout_minutes)

    def start_for_order(
        self, order: Order, actor: User | None, picked_id: UUID | None = None
    ) -> None:
        if order.delivery_option != DeliveryOption.INSTANT:
            return
        request = self._requests.latest_for_order(order.id)
        if (
            request is None
            or not request.is_partner_matched
            or request.status != DeliveryRequestStatus.REQUESTED
        ):
            return
        candidates = picked_first(self.ranked_candidates(request.id), picked_id)
        offer = self._offers.start(KIND, request.id, candidates, self.window(), actor)
        self._follow_up(request.id, offer)

    def decline(self, request_id: UUID, actor: User) -> None:
        following = self._offers.reject(
            KIND, request_id, self.ranked_candidates(request_id), self.window(), actor
        )
        self._follow_up(request_id, following)

    def pass_on(self, request_id: UUID, partner_id: UUID, admin: User) -> None:
        try:
            following = self._offers.pass_on(
                KIND,
                request_id,
                partner_id,
                self.ranked_candidates(request_id),
                self.window(),
                admin,
            )
        except ConflictError:
            return
        self._follow_up(request_id, following)

    def withdraw_for_order(self, order_id: UUID, actor: User) -> None:
        request = self._requests.latest_for_order(order_id)
        if request is not None and request.is_partner_matched:
            self._offers.withdraw(KIND, request.id, actor)

    def offered(self, offer: Offer) -> None:
        request = self._requests.get(offer.subject_id, for_update=True)
        order = self._orders.get(request.order_id) if request is not None else None
        if request is None or order is None:
            self._db.rollback()
            return
        request.expires_at = offer.expires_at
        self._db.commit()
        self._notifications.notify_delivery_alert(
            offer.candidate_id,
            None,
            NotificationType.DELIVERY_OFFERED,
            request.id,
            order.order_number,
        )

    def exhausted(self, subject_id: UUID) -> None:
        request = self._requests.get(subject_id, for_update=True)
        if request is None or request.status != DeliveryRequestStatus.REQUESTED:
            self._db.rollback()
            return
        order = self._orders.get(request.order_id)
        request.status = DeliveryRequestStatus.EXPIRED
        request.decided_at = naive_app_now()
        self._db.commit()
        self._log_expired(request)
        if order is None:
            return
        self._notifications.notify_delivery(
            order.customer_id,
            None,
            NotificationType.DELIVERY_WAITING_FOR_PARTNER,
            request.id,
            order.order_number,
        )
        self._escalations.raise_for_instant_delivery(
            request.id,
            order.order_number,
            order.shipping_village_id,
            NotificationType.DELIVERY_NO_PARTNER_ESCALATED,
            None,
        )

    def _follow_up(self, request_id: UUID, offer: Offer | None) -> None:
        if offer is None:
            self.exhausted(request_id)
        else:
            self.offered(offer)

    def _involved_user_ids(self, order: Order) -> set[UUID]:
        involved = {order.customer_id, order.handover_recipient_id}
        if order.business_id is not None:
            business = self._businesses.get_by_id(order.business_id)
            if business is not None:
                involved.add(business.owner_id)
        elif order.deal is not None:
            involved.add(order.deal.created_by)
            if order.deal.participating_business is not None:
                involved.add(order.deal.participating_business.owner_id)
        return involved

    def _cancellation_histories(
        self, partner_ids: Collection[UUID]
    ) -> dict[UUID, ResponseHistory]:
        since = naive_app_now() - RESPONSE_HISTORY_WINDOW
        accepted = self._offers.accepted_counts(KIND, partner_ids)
        cancelled = self._requests.courier_cancellation_counts(partner_ids, since)
        return {
            partner_id: ResponseHistory(
                received=max(accepted.get(partner_id, 0), count), missed=count
            )
            for partner_id, count in cancelled.items()
        }

    def _log_expired(self, request: DeliveryRequest) -> None:
        self._activity_logs.log(
            actor=None,
            action=ActivityAction.DELIVERY_EXPIRED,
            entity_type=ENTITY_TYPE,
            entity_id=request.id,
        )
