from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.models.escalation import Escalation
from app.models.notification import NotificationType
from app.models.offer import OfferKind
from app.models.user import User
from app.repositories.escalation_repository import EscalationRepository
from app.repositories.gis_village_repository import GisVillageRepository
from app.services.activity_log_service import ActivityLogService
from app.services.notification_service import NotificationService

ENTITY_TYPE = "escalation"


class EscalationService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._escalations = EscalationRepository(db)
        self._villages = GisVillageRepository(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def raise_for_deal_publication(
        self, deal_id: UUID, deal_name: str, village_id: UUID, actor: User | None
    ) -> Escalation:
        escalation = self._record(OfferKind.DEAL_PUBLICATION, deal_id, village_id, actor)
        village = self._villages.get_by_id_without_geometry(village_id)
        self._notifications.notify_deal_publication_escalated(
            village.native_admin_id if village is not None else None, deal_id, deal_name
        )
        return escalation

    def raise_for_deal_participation(
        self, deal_id: UUID, deal_name: str, village_id: UUID, actor: User | None
    ) -> Escalation:
        escalation = self._record(OfferKind.DEAL_PARTICIPATION, deal_id, village_id, actor)
        village = self._villages.get_by_id_without_geometry(village_id)
        self._notifications.notify_deal_participation_escalated(
            village.native_admin_id if village is not None else None, deal_id, deal_name
        )
        return escalation

    def raise_for_instant_delivery(
        self,
        request_id: UUID,
        order_number: str,
        village_id: UUID | None,
        type_: NotificationType,
        actor: User | None,
    ) -> None:
        native_admin_id = None
        if village_id is not None:
            self._record(OfferKind.INSTANT_DELIVERY, request_id, village_id, actor)
            village = self._villages.get_by_id_without_geometry(village_id)
            native_admin_id = village.native_admin_id if village is not None else None
        self._notifications.notify_delivery_escalated(
            native_admin_id, type_, request_id, order_number
        )

    def _record(
        self, kind: OfferKind, subject_id: UUID, village_id: UUID, actor: User | None
    ) -> Escalation:
        escalation = self._escalations.add(
            Escalation(kind=kind, subject_id=subject_id, village_id=village_id)
        )
        self._db.commit()
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.ESCALATION_RAISED,
            entity_type=ENTITY_TYPE,
            entity_id=escalation.id,
            metadata={
                "kind": kind.value,
                "subject_id": str(subject_id),
                "village_id": str(village_id),
            },
        )
        return escalation
