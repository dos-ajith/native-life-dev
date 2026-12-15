from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import DeliveryRequestMessages, OfferMessages
from app.core.timezone import naive_app_now
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.notification import NotificationType
from app.models.offer import Offer
from app.models.order import Order, OrderStatus, PaymentMethod
from app.models.user import User
from app.plugins.registry import PluginRegistry
from app.repositories.delivery_partner_repository import DeliveryPartnerRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.offer_repository import OfferRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.schemas.courier import CourierOfferRead
from app.schemas.delivery_route import GeoPoint
from app.services.activity_log_service import ActivityLogService
from app.services.distance import rounded_km
from app.services.escalation_service import EscalationService
from app.services.instant_delivery_search import KIND, InstantDeliverySearch
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferService
from app.services.order_cancellation import OrderCancellation
from app.services.order_refunds import refund_amount_due

ENTITY_TYPE = "delivery_request"
CANCELLABLE_ORDER_STATUSES = frozenset(
    {OrderStatus.PENDING, OrderStatus.CONFIRMED, OrderStatus.SHIPPED}
)


class InstantJobService:
    def __init__(self, db: Session, registry: PluginRegistry | None = None) -> None:
        self._db = db
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._offer_rows = OfferRepository(db)
        self._availability = PartnerAvailabilityRepository(db)
        self._partners = DeliveryPartnerRepository(db)
        self._offers = OfferService(db)
        self._search = InstantDeliverySearch(db)
        self._cancellation = OrderCancellation(db, registry)
        self._escalations = EscalationService(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_offers(self, actor: User) -> list[CourierOfferRead]:
        offers = self._offer_rows.list_pending_for_candidate(KIND, actor.id, naive_app_now())
        reads = (self._offer_read(offer) for offer in offers)
        return [read for read in reads if read is not None]

    def accept(self, request_id: UUID, actor: User) -> None:
        self._availability.lock_offering()
        request = self._requests.get(request_id, for_update=True)
        if (
            request is None
            or request.status != DeliveryRequestStatus.REQUESTED
            or self._partners.get(actor.id) is None
        ):
            self._db.rollback()
            raise ConflictError(OfferMessages.NOT_OPEN)
        if self._availability.is_on_a_job(actor.id):
            self._db.rollback()
            raise ConflictError(DeliveryRequestMessages.JOB_IN_PROGRESS)
        order = self._order_of(request)
        now = naive_app_now()
        request.status = DeliveryRequestStatus.ACCEPTED
        request.courier_id = actor.id
        request.decided_at = now
        request.delivery_date = now.date()
        order.expected_delivery_date = now.date()
        self._offers.accept(KIND, request.id, actor)
        self._log(request, order, actor, ActivityAction.DELIVERY_ACCEPTED)
        self._notifications.notify_delivery(
            order.customer_id,
            actor.id,
            NotificationType.DELIVERY_ACCEPTED,
            request.id,
            order.order_number,
        )

    def reject(self, request_id: UUID, actor: User) -> None:
        self._search.decline(request_id, actor)

    def cancel(self, request_id: UUID, actor: User) -> None:
        assigned = self._requests.get_for_courier(request_id, actor.id)
        if assigned is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        order = self._orders.get(assigned.order_id, for_update=True)
        request = self._requests.get(request_id, for_update=True)
        if order is None or request is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        if not self._can_cancel(request, order):
            self._db.rollback()
            raise BusinessRuleError(DeliveryRequestMessages.CANNOT_CANCEL)
        now = naive_app_now()
        request.status = DeliveryRequestStatus.CANCELLED
        request.decided_at = now
        request.courier_cancelled_at = now
        self._db.flush()
        self._cancellation.cancel(
            order,
            actor,
            DeliveryRequestMessages.PARTNER_CANCELLATION_REASON,
            CANCELLABLE_ORDER_STATUSES,
        )
        self._log(request, order, actor, ActivityAction.DELIVERY_PARTNER_CANCELLED)
        self._announce_cancelled(request, order, actor)

    def _can_cancel(self, request: DeliveryRequest, order: Order) -> bool:
        return (
            request.is_partner_matched
            and request.status == DeliveryRequestStatus.ACCEPTED
            and request.started_at is None
            and request.picked_up_at is None
            and request.attempt_count == 0
            and order.status in CANCELLABLE_ORDER_STATUSES
        )

    def _announce_cancelled(self, request: DeliveryRequest, order: Order, actor: User) -> None:
        refund = refund_amount_due(order)
        self._notifications.notify_delivery(
            order.customer_id,
            None,
            (
                NotificationType.DELIVERY_PARTNER_CANCELLED_REFUND_DUE
                if refund is not None
                else NotificationType.DELIVERY_PARTNER_CANCELLED
            ),
            request.id,
            order.order_number,
            amount=refund,
        )
        self._escalations.raise_for_instant_delivery(
            request.id,
            order.order_number,
            order.shipping_village_id,
            NotificationType.DELIVERY_CANCELLATION_ESCALATED,
            actor,
        )

    def _offer_read(self, offer: Offer) -> CourierOfferRead | None:
        request = self._requests.get(offer.subject_id)
        order = self._orders.get(request.order_id) if request is not None else None
        if request is None or order is None:
            return None
        pickup = self._search.pickup_for(order)
        latitude, longitude = order.shipping_latitude, order.shipping_longitude
        if pickup is None or latitude is None or longitude is None:
            return None
        distance = request.distance_km
        if distance is None:
            distance = rounded_km(
                self._requests.distance_km(
                    (pickup.latitude, pickup.longitude), (latitude, longitude)
                )
            )
        return CourierOfferRead(
            request_id=request.id,
            order_number=order.order_number,
            pickup_name=pickup.name,
            pickup_address=pickup.address,
            pickup=GeoPoint(latitude=pickup.latitude, longitude=pickup.longitude),
            shipping_address=order.shipping_address,
            destination=GeoPoint(latitude=latitude, longitude=longitude),
            distance_km=distance,
            delivery_fee=order.delivery_fee,
            payment_method=order.payment_method,
            amount_to_collect=(
                order.total_amount
                if order.payment_method == PaymentMethod.CASH_ON_DELIVERY
                else Decimal(0)
            ),
            currency=order.currency,
            offered_at=offer.offered_at,
            expires_at=offer.expires_at,
        )

    def _order_of(self, request: DeliveryRequest) -> Order:
        order = self._orders.get(request.order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        return order

    def _log(self, request: DeliveryRequest, order: Order, actor: User, action: str) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=request.id,
            metadata={"order_id": str(order.id)},
        )
