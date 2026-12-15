from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.timezone import naive_app_now
from app.models.delivery_route import DeliveryRoute
from app.models.escalation import Escalation, EscalationResolution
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
        self._notifications.notify_deal_publication_escalated(
            self._native_admin_of(village_id), deal_id, deal_name
        )
        return escalation

    def raise_for_deal_participation(
        self, deal_id: UUID, deal_name: str, village_id: UUID, actor: User | None
    ) -> Escalation:
        escalation = self._record(OfferKind.DEAL_PARTICIPATION, deal_id, village_id, actor)
        self._notifications.notify_deal_participation_escalated(
            self._native_admin_of(village_id), deal_id, deal_name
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
            native_admin_id = self._native_admin_of(village_id)
        self._notifications.notify_delivery_escalated(
            native_admin_id, type_, request_id, order_number
        )

    def raise_for_route_run(self, run_id: UUID, route: DeliveryRoute) -> None:
        self._record(OfferKind.ROUTE_RUN, run_id, route.village_id, None)
        self._notifications.notify_route_run_escalated(
            self._native_admin_of(route.village_id), route.id, route.name
        )

    def resolve_accepted(self, kind: OfferKind, subject_id: UUID) -> list[Escalation]:
        escalations = self._escalations.list_open_for_subject(kind, subject_id)
        for escalation in escalations:
            escalation.resolution = EscalationResolution.ACCEPTED
            escalation.resolved_at = naive_app_now()
        return escalations

    def log_accepted(self, escalations: Sequence[Escalation], actor: User) -> None:
        for escalation in escalations:
            self._log(actor, ActivityAction.ESCALATION_ACCEPTED, escalation)

    def _native_admin_of(self, village_id: UUID) -> UUID | None:
        village = self._villages.get_by_id_without_geometry(village_id)
        return village.native_admin_id if village is not None else None

    def _record(
        self, kind: OfferKind, subject_id: UUID, village_id: UUID, actor: User | None
    ) -> Escalation:
        open_escalations = self._escalations.list_open_for_subject(kind, subject_id)
        if open_escalations:
            escalation = open_escalations[0]
            escalation.subject_id = subject_id
            escalation.village_id = village_id
            action = ActivityAction.ESCALATION_RETURNED
        else:
            escalation = self._escalations.add(
                Escalation(kind=kind, subject_id=subject_id, village_id=village_id)
            )
            action = ActivityAction.ESCALATION_RAISED
        self._db.commit()
        self._log(actor, action, escalation)
        return escalation

    def _log(self, actor: User | None, action: str, escalation: Escalation) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=escalation.id,
            metadata={
                "kind": escalation.kind.value,
                "subject_id": str(escalation.subject_id),
                "village_id": str(escalation.village_id),
            },
        )
