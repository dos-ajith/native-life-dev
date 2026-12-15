from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, NotFoundError
from app.core.formatting_context import get_datetime_formats
from app.core.messages import DeliveryRequestMessages
from app.core.storage import delete_private_document, save_delivery_proof
from app.models.delivery_attempt import DeliveryAttempt, DeliveryFailureReason
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.notification import NotificationType
from app.models.order import Order, OrderStatus
from app.models.user import User
from app.plugins.registry import PluginRegistry
from app.repositories.delivery_attempt_repository import DeliveryAttemptRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.delivery_settings_repository import DeliverySettingsRepository
from app.repositories.order_repository import OrderRepository
from app.services.activity_log_service import ActivityLogService
from app.services.deal_expiry_service import deal_clock_now
from app.services.delivery_attempt_policy import DeliveryAttemptPolicy, is_final_attempt
from app.services.delivery_route_run_service import require_running
from app.services.delivery_schedule import next_working_day
from app.services.notification_service import NotificationService
from app.services.order_cancellation import OrderCancellation
from app.services.order_refunds import refund_amount_due
from app.services.returned_order_notifier import ReturnedOrderNotifier
from app.utils.datetime_format import format_date

ENTITY_TYPE = "delivery_request"
RETURNABLE_ORDER_STATUSES = frozenset({OrderStatus.CONFIRMED, OrderStatus.SHIPPED})


@dataclass(frozen=True)
class FailedAttempt:
    reason: DeliveryFailureReason
    note: str | None
    photo: UploadFile | None


class DeliveryFailureService:
    def __init__(
        self, db: Session, private_upload_dir: str, registry: PluginRegistry | None = None
    ) -> None:
        self._db = db
        self._private_upload_dir = private_upload_dir
        self._requests = DeliveryRequestRepository(db)
        self._runs = DeliveryRouteRunRepository(db)
        self._attempts = DeliveryAttemptRepository(db)
        self._delivery_settings = DeliverySettingsRepository(db)
        self._orders = OrderRepository(db)
        self._policy = DeliveryAttemptPolicy(db)
        self._cancellation = OrderCancellation(db, registry)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)
        self._returned_orders = ReturnedOrderNotifier(db)

    def fail(self, request_id: UUID, attempt: FailedAttempt, actor: User) -> bool:
        if attempt.reason == DeliveryFailureReason.OTHER and not attempt.note:
            raise BusinessRuleError(DeliveryRequestMessages.NOTE_REQUIRED)
        request = self._assigned_request(request_id, actor)
        order = self._order_of(request)
        if request.is_partner_matched:
            self._ensure_can_report_instant(request, attempt)
        now = deal_clock_now()
        if request.delivery_date > now.date():
            raise BusinessRuleError(DeliveryRequestMessages.TOO_EARLY)
        if not request.is_partner_matched:
            require_running(self._runs, request.route_id)
        if order.status not in RETURNABLE_ORDER_STATUSES:
            raise BusinessRuleError(DeliveryRequestMessages.NOT_DELIVERABLE)
        photo_path = (
            save_delivery_proof(attempt.photo, self._private_upload_dir)
            if attempt.photo is not None
            else None
        )
        request.attempt_count += 1
        final = request.is_partner_matched or is_final_attempt(
            attempt.reason, request.attempt_count, self._policy.max_attempts()
        )
        try:
            self._attempts.add(
                DeliveryAttempt(
                    delivery_request_id=request.id,
                    courier_id=actor.id,
                    attempt_number=request.attempt_count,
                    reason=attempt.reason,
                    note=attempt.note,
                    proof_image_path=photo_path,
                    attempted_at=now,
                )
            )
            request.started_at = None
            if request.is_partner_matched:
                self._send_back(request, order, actor)
            elif final:
                self._return(request, order, attempt.reason, actor)
            else:
                self._reschedule(request, order, now.date(), actor)
        except Exception:
            self._db.rollback()
            if photo_path is not None:
                delete_private_document(photo_path)
            raise
        return final

    def _ensure_can_report_instant(self, request: DeliveryRequest, attempt: FailedAttempt) -> None:
        if request.picked_up_at is None:
            raise BusinessRuleError(DeliveryRequestMessages.FAIL_BEFORE_PICKUP)
        if attempt.photo is None:
            raise BusinessRuleError(DeliveryRequestMessages.FAIL_PHOTO_REQUIRED)

    def _reschedule(self, request: DeliveryRequest, order: Order, today: date, actor: User) -> None:
        settings = (
            self._delivery_settings.get_by_user(request.promoter_id)
            if request.promoter_id
            else None
        )
        request.delivery_date = (
            next_working_day(settings, today) if settings else today + timedelta(days=1)
        )
        order.expected_delivery_date = request.delivery_date
        self._db.commit()
        self._log(request, order, actor, ActivityAction.DELIVERY_ATTEMPT_FAILED)
        new_date = format_date(request.delivery_date, get_datetime_formats()[0])
        self._notifications.notify_delivery(
            order.customer_id,
            None,
            NotificationType.DELIVERY_ATTEMPT_FAILED,
            request.id,
            order.order_number,
            delivery_date=new_date,
        )
        if order.representative_id is not None:
            self._notifications.notify_represented_order(
                order.representative_id,
                None,
                NotificationType.REPRESENTED_DELIVERY_ATTEMPT_FAILED,
                order.id,
                order.order_number,
                delivery_date=new_date,
            )
        if request.promoter_id is not None:
            self._notifications.notify_delivery_alert(
                request.promoter_id,
                actor.id,
                NotificationType.DELIVERY_STOP_RESCHEDULED,
                request.id,
                order.order_number,
                delivery_date=new_date,
            )

    def _send_back(self, request: DeliveryRequest, order: Order, actor: User) -> None:
        request.status = DeliveryRequestStatus.FAILED
        request.decided_at = deal_clock_now()
        self._db.commit()
        self._log(request, order, actor, ActivityAction.DELIVERY_FAILED)
        self._returned_orders.notify_returning(order)

    def _return(
        self,
        request: DeliveryRequest,
        order: Order,
        reason: DeliveryFailureReason,
        actor: User,
    ) -> None:
        request.status = DeliveryRequestStatus.FAILED
        request.decided_at = deal_clock_now()
        self._db.flush()
        self._cancellation.cancel(
            order,
            actor,
            DeliveryRequestMessages.RETURNED_CANCELLATION_REASON.format(reason=reason.value),
            RETURNABLE_ORDER_STATUSES,
        )
        self._log(request, order, actor, ActivityAction.DELIVERY_FAILED)
        refund = refund_amount_due(order)
        self._notifications.notify_delivery(
            order.customer_id,
            None,
            (
                NotificationType.DELIVERY_FAILED_REFUND_DUE
                if refund is not None
                else NotificationType.DELIVERY_FAILED
            ),
            request.id,
            order.order_number,
            amount=refund,
        )
        if request.promoter_id is not None:
            self._notifications.notify_delivery(
                request.promoter_id,
                actor.id,
                NotificationType.DELIVERY_RETURNED,
                request.id,
                order.order_number,
            )

    def _log(self, request: DeliveryRequest, order: Order, actor: User, action: str) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=request.id,
            metadata={"order_id": str(order.id), "attempt": request.attempt_count},
        )

    def _assigned_request(self, request_id: UUID, actor: User) -> DeliveryRequest:
        if self._requests.get_for_courier(request_id, actor.id) is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        request = self._requests.get(request_id, for_update=True)
        if request is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        if request.status == DeliveryRequestStatus.DELIVERED:
            raise BusinessRuleError(DeliveryRequestMessages.ALREADY_DELIVERED)
        if request.status != DeliveryRequestStatus.ACCEPTED:
            raise BusinessRuleError(DeliveryRequestMessages.NOT_DELIVERABLE)
        return request

    def _order_of(self, request: DeliveryRequest) -> Order:
        order = self._orders.get(request.order_id)
        if order is None:
            raise NotFoundError(DeliveryRequestMessages.NOT_FOUND)
        return order
