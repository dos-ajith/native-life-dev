from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError
from app.core.messages import DeliveryPartnerMessages
from app.core.timezone import naive_app_now
from app.models.delivery_partner_suspension import DeliveryPartnerSuspension
from app.models.user import User
from app.repositories.delivery_partner_suspension_repository import (
    DeliveryPartnerSuspensionRepository,
)
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.services.activity_log_service import ActivityLogService
from app.services.notification_service import NotificationService
from app.services.partner_offer_handover import PartnerOfferHandover

ENTITY_TYPE = "delivery_partner"


class DeliveryPartnerSuspensionService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._suspensions = DeliveryPartnerSuspensionRepository(db)
        self._availability = PartnerAvailabilityRepository(db)
        self._handover = PartnerOfferHandover(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def suspend(self, partner: User, reason: str, admin: User) -> None:
        if self._suspensions.get_active(partner.id) is not None:
            raise ConflictError(DeliveryPartnerMessages.ALREADY_SUSPENDED)
        try:
            self._suspensions.add(
                DeliveryPartnerSuspension(
                    user_id=partner.id, reason=reason, suspended_by_id=admin.id
                )
            )
        except IntegrityError as exc:
            self._db.rollback()
            raise ConflictError(DeliveryPartnerMessages.ALREADY_SUSPENDED) from exc
        self._availability.take_offline(partner.id)
        self._db.commit()
        self._log(admin, ActivityAction.DELIVERY_PARTNER_SUSPENDED, partner.id, reason)
        self._notifications.notify_partner_suspended(partner.id, admin, reason)
        self._handover.pass_on_all(partner.id, admin)

    def reactivate(self, partner: User, reason: str, admin: User) -> None:
        suspension = self._suspensions.get_active(partner.id, for_update=True)
        if suspension is None:
            raise ConflictError(DeliveryPartnerMessages.NOT_SUSPENDED)
        suspension.reactivated_at = naive_app_now()
        suspension.reactivated_by_id = admin.id
        suspension.reactivation_reason = reason
        self._db.commit()
        self._log(admin, ActivityAction.DELIVERY_PARTNER_REACTIVATED, partner.id, reason)
        self._notifications.notify_partner_reactivated(partner.id, admin, reason)

    def _log(self, admin: User, action: str, partner_id: UUID, reason: str) -> None:
        self._activity_logs.log(
            actor=admin,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=partner_id,
            metadata={"reason": reason},
        )
