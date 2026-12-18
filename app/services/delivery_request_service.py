from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.messages import DeliveryRequestMessages, OrderMessages
from app.core.timezone import to_naive_app_time
from app.models.delivery_request import (
    DeliveryRequest,
    DeliveryRequestStatus,
)
from app.models.notification import NotificationType
from app.models.order import DeliveryOption, Order, OrderStatus
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.delivery_attempt_repository import DeliveryAttemptRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.delivery_settings_repository import DeliverySettingsRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.repositories.user_repository import UserRepository
from app.schemas.delivery_attempt import DeliveryAttemptRead
from app.schemas.delivery_request import (
    DeliveryRequestRead,
    DeliveryReRequest,
    RiderLocationRead,
)
from app.schemas.delivery_route import GeoPoint
from app.services.activity_log_service import ActivityLogService
from app.services.deal_availability import earliest_delivery
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_plan_service import (
    DeliveryPlan,
    DeliveryPlanService,
    DeliveryTarget,
    expected_delivery_fields,
)
from app.services.earning_ledger import EarningLedger
from app.services.handover_otp import handover_otp, otp_expires_at, otp_is_active
from app.services.instant_delivery_search import InstantDeliverySearch
from app.services.live_location_store import get_live_location_store
from app.services.notification_service import NotificationService

ENTITY_TYPE = "delivery_request"


@dataclass(frozen=True)
class CancelledStop:
    request_id: UUID
    courier_id: UUID


RESCHEDULABLE_ORDER_STATUSES = frozenset({OrderStatus.PENDING, OrderStatus.CONFIRMED})
OPEN_STATUSES = frozenset({DeliveryRequestStatus.REQUESTED})


def _person_name(user: User | None) -> str | None:
    return f"{user.first_name} {user.last_name}" if user is not None else None


def _join_next_run(request: DeliveryRequest) -> None:
    request.status = DeliveryRequestStatus.ACCEPTED
    request.decided_at = deal_clock_now()


def _destination(order: Order) -> GeoPoint | None:
    if order.shipping_latitude is None or order.shipping_longitude is None:
        return None
    return GeoPoint(latitude=order.shipping_latitude, longitude=order.shipping_longitude)


class DeliveryRequestService:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._db = db
        self._requests = DeliveryRequestRepository(db)
        self._routes = DeliveryRouteRepository(db)
        self._runs = DeliveryRouteRunRepository(db)
        self._settings = DeliverySettingsRepository(db)
        self._orders = OrderRepository(db)
        self._attempts = DeliveryAttemptRepository(db)
        self._live = get_live_location_store()
        self._users = UserRepository(db)
        self._invitations = DealInvitationRepository(db)
        self._plans = DeliveryPlanService(db)
        self._availability = PartnerAvailabilityRepository(db)
        self._search = InstantDeliverySearch(db, publisher)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)
        self._earnings = EarningLedger(db)

    def create(
        self, order: Order, plan: DeliveryPlan, hold: bool = False
    ) -> DeliveryRequest | None:
        if (
            plan.option == DeliveryOption.SELF_PICKUP
            or plan.delivery_date is None
            or plan.expires_at is None
        ):
            return None
        request = DeliveryRequest(
            order_id=order.id,
            option=plan.option,
            delivery_date=plan.delivery_date,
            route_id=plan.route_id,
            promoter_id=None if plan.option == DeliveryOption.INSTANT else plan.promoter_id,
            expires_at=plan.expires_at,
            distance_km=plan.distance_km,
        )
        if hold:
            request.status = DeliveryRequestStatus.AWAITING_PAYMENT
            request.held_at = deal_clock_now()
        elif request.option == DeliveryOption.ROUTE:
            _join_next_run(request)
        return self._requests.add(request)

    def release_held(self, order: Order) -> list[DeliveryRequest]:
        released = self._requests.list_held_for_order(order.id)
        for request in released:
            request.held_at = None
            if request.option == DeliveryOption.ROUTE:
                _join_next_run(request)
            else:
                request.status = DeliveryRequestStatus.REQUESTED
        return released

    def announce_released(self, request: DeliveryRequest, order: Order, actor: User) -> None:
        self._db.commit()
        self._log_requested(request, order, actor)

    def announce(
        self, request: DeliveryRequest | None, order: Order, actor: User | None
    ) -> None:
        if request is None:
            return
        self._log_requested(request, order, actor)

    def _log_requested(
        self, request: DeliveryRequest, order: Order, actor: User | None
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DELIVERY_REQUESTED,
            entity_type=ENTITY_TYPE,
            entity_id=request.id,
            metadata={"order_id": str(order.id), "option": request.option.value},
        )

    def cancel_for_order(self, order_id: UUID) -> list[CancelledStop]:
        held = self._requests.list_held_for_order(order_id)
        stops: list[CancelledStop] = []
        for request in [*self._requests.list_active_for_order(order_id), *held]:
            if request.status == DeliveryRequestStatus.ACCEPTED and request.courier_id:
                stops.append(CancelledStop(request.id, request.courier_id))
            request.status = DeliveryRequestStatus.CANCELLED
            request.decided_at = deal_clock_now()
        return stops

    def notify_cancelled_stops(
        self, stops: list[CancelledStop], order_number: str, actor: User
    ) -> None:
        for stop in stops:
            self._notifications.notify_delivery_alert(
                stop.courier_id,
                actor.id,
                NotificationType.DELIVERY_STOP_CANCELLED,
                stop.request_id,
                order_number,
            )

    def expire_overdue(self) -> int:
        overdue = self._requests.list_overdue(deal_clock_now())
        expired: list[tuple[UUID, UUID, str]] = []
        for request in overdue:
            order = self._orders.get(request.order_id)
            request.status = DeliveryRequestStatus.EXPIRED
            request.decided_at = deal_clock_now()
            if order is not None:
                expired.append((request.id, order.customer_id, order.order_number))
        self._db.commit()
        for request_id, customer_id, order_number in expired:
            self._activity_logs.log(
                actor=None,
                action=ActivityAction.DELIVERY_EXPIRED,
                entity_type=ENTITY_TYPE,
                entity_id=request_id,
            )
            self._notifications.notify_delivery(
                customer_id, None, NotificationType.DELIVERY_EXPIRED, request_id, order_number
            )
        return len(overdue)

    def list_for_promoter(
        self, status: DeliveryRequestStatus, actor: User
    ) -> list[DeliveryRequestRead]:
        self.expire_overdue()
        requests = self._requests.list_for_promoter(actor.id, {status})
        return [self._read(request) for request in requests]

    def get_for_order(self, order_id: UUID, actor: User) -> DeliveryRequestRead:
        self.expire_overdue()
        order = self._own_order(order_id, actor)
        return self._read_tracked(order, show_otp=order.representative_id is None)

    def get_for_representative(self, order_id: UUID, actor: User) -> DeliveryRequestRead:
        self.expire_overdue()
        order = self._orders.get_for_representative(order_id, actor.id)
        if order is None:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        return self._read_tracked(order, show_otp=True)

    def _read_tracked(self, order: Order, show_otp: bool) -> DeliveryRequestRead:
        request = self._requests.latest_for_order(order.id)
        if request is None:
            raise NotFoundError(DeliveryRequestMessages.NO_DELIVERY)
        return self._read(request, with_rider=True, show_otp=show_otp)

    def re_request(
        self, order_id: UUID, payload: DeliveryReRequest, actor: User
    ) -> DeliveryRequestRead:
        self.expire_overdue()
        order = self._own_order(order_id, actor)
        previous = self._requests.latest_for_order(order.id)
        if previous is None:
            raise NotFoundError(DeliveryRequestMessages.NO_DELIVERY)
        if previous.status not in {DeliveryRequestStatus.REJECTED, DeliveryRequestStatus.EXPIRED}:
            raise BusinessRuleError(DeliveryRequestMessages.NOT_RETRYABLE)
        if (
            order.status not in RESCHEDULABLE_ORDER_STATUSES
            or order.delivery_option == DeliveryOption.SELF_PICKUP
        ):
            raise BusinessRuleError(DeliveryRequestMessages.ORDER_CLOSED)
        if previous.option == DeliveryOption.INSTANT:
            return self.search_again(order, previous, actor)
        plan = self._plans.plan(
            previous.option,
            DeliveryTarget.from_order(order),
            payload.route_id,
            self._deal_promoter_id(order),
            earliest_delivery(order.deal, deal_clock_now()),
        )
        order.total_amount = order.total_amount - order.delivery_fee + plan.fee
        order.delivery_fee = plan.fee
        for field, value in expected_delivery_fields(plan).items():
            setattr(order, field, value)
        order.promoter_id = plan.promoter_id
        request = self.create(order, plan)
        self._db.commit()
        self._earnings.sync_order(order.id, actor)
        self.announce(request, order, actor)
        if request is None:
            raise NotFoundError(DeliveryRequestMessages.NO_DELIVERY)
        return self._read(request)

    def _partner_location(
        self, request: DeliveryRequest, courier_id: UUID
    ) -> RiderLocationRead | None:
        if request.status != DeliveryRequestStatus.ACCEPTED:
            return None
        availability = self._availability.get_by_user(courier_id)
        if availability is None or not availability.is_online:
            return None
        return RiderLocationRead(
            location=GeoPoint(latitude=availability.latitude, longitude=availability.longitude),
            updated_at=availability.location_updated_at,
        )

    def search_again(
        self,
        order: Order,
        previous: DeliveryRequest,
        actor: User | None,
        picked_id: UUID | None = None,
    ) -> DeliveryRequestRead:
        now = deal_clock_now()
        plan = DeliveryPlan(
            option=DeliveryOption.INSTANT,
            fee=order.delivery_fee,
            delivery_date=now.date(),
            expires_at=now,
            distance_km=previous.distance_km,
        )
        order.expected_delivery_date = now.date()
        request = self.create(order, plan)
        if request is None:
            raise NotFoundError(DeliveryRequestMessages.NO_DELIVERY)
        self._db.commit()
        self._earnings.sync_order(order.id, actor)
        self.announce(request, order, actor)
        if order.status == OrderStatus.CONFIRMED:
            self._search.start_for_order(order, actor, picked_id)
        return self._read(request)

    def _deal_promoter_id(self, order: Order) -> UUID | None:
        if order.deal_id is None:
            return None
        return self._invitations.accepted_user_id(order.deal_id)

    def _own_order(self, order_id: UUID, actor: User) -> Order:
        order = self._orders.get(order_id)
        if order is None or order.customer_id != actor.id:
            raise NotFoundError(OrderMessages.NOT_FOUND)
        return order

    def _order_of(self, request: DeliveryRequest) -> Order:
        order = self._orders.get(request.order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        return order

    def _run_partner(self, request: DeliveryRequest) -> User | None:
        if request.route_id is None:
            return None
        courier_id = self._runs.courier_on(request.route_id, request.delivery_date)
        return self._users.get_by_id_including_deleted(courier_id) if courier_id else None

    def _read(
        self, request: DeliveryRequest, with_rider: bool = False, show_otp: bool = False
    ) -> DeliveryRequestRead:
        order = self._order_of(request)
        route = self._routes.get_by_id(request.route_id) if request.route_id else None
        promoter = (
            self._users.get_by_id_including_deleted(request.promoter_id)
            if request.promoter_id
            else None
        )
        courier = (
            self._users.get_by_id_including_deleted(request.courier_id)
            if request.is_partner_matched and request.courier_id
            else None
        )
        rider = None
        live = (
            self._live.latest(route.id)
            if with_rider and request.status == DeliveryRequestStatus.ACCEPTED and route
            else None
        )
        if live is not None:
            rider = RiderLocationRead(
                location=GeoPoint(latitude=live.latitude, longitude=live.longitude),
                updated_at=to_naive_app_time(live.recorded_at),
            )
        elif (
            with_rider
            and request.status == DeliveryRequestStatus.ACCEPTED
            and route is not None
            and route.current_latitude is not None
            and route.current_longitude is not None
            and route.location_updated_at is not None
        ):
            rider = RiderLocationRead(
                location=GeoPoint(
                    latitude=route.current_latitude, longitude=route.current_longitude
                ),
                updated_at=route.location_updated_at,
            )
        if with_rider and courier is not None:
            rider = self._partner_location(request, courier.id)
        otp_visible = (
            show_otp
            and request.status == DeliveryRequestStatus.ACCEPTED
            and otp_is_active(request, deal_clock_now())
        )
        return DeliveryRequestRead(
            id=request.id,
            order_id=order.id,
            order_number=order.order_number,
            option=request.option,
            status=request.status,
            delivery_date=request.delivery_date,
            expires_at=request.expires_at,
            decided_at=request.decided_at,
            fee=order.delivery_fee if order.delivery_fee is not None else Decimal(0),
            route_id=request.route_id,
            route_name=route.name if route is not None else None,
            route_start=(
                GeoPoint(latitude=route.start_latitude, longitude=route.start_longitude)
                if route is not None
                else None
            ),
            route_end=(
                GeoPoint(latitude=route.end_latitude, longitude=route.end_longitude)
                if route is not None
                else None
            ),
            promoter_id=request.promoter_id,
            promoter_name=_person_name(promoter),
            delivery_partner_name=_person_name(courier or self._run_partner(request)),
            customer_name=order.customer_name,
            shipping_address=order.shipping_address,
            destination=_destination(order),
            rider_location=rider,
            picked_up_at=request.picked_up_at,
            returned_at=request.returned_at,
            started_at=request.started_at,
            delivered_at=request.delivered_at,
            handover_otp=(
                handover_otp(request.id, request.handover_otp_version) if otp_visible else None
            ),
            handover_otp_expires_at=otp_expires_at(request) if otp_visible else None,
            proof_available=request.proof_image_path is not None,
            attempt_count=request.attempt_count,
            attempts=[
                DeliveryAttemptRead.of(attempt)
                for attempt in self._attempts.list_for_request(request.id)
            ],
        )
