from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.models.deal import Deal
from app.models.offer import OfferKind
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.deal_repository import DealRepository
from app.services.activity_log_service import ActivityLogService
from app.services.escalation_service import EscalationService
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferService

ENTITY_TYPE = "deal"
OTHER_KIND = {
    OfferKind.DEAL_PUBLICATION: OfferKind.DEAL_PARTICIPATION,
    OfferKind.DEAL_PARTICIPATION: OfferKind.DEAL_PUBLICATION,
}


class DealDraftReturn:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._invitations = DealInvitationRepository(db)
        self._offers = OfferService(db)
        self._escalations = EscalationService(db)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def after_failed(self, kind: OfferKind, deal_id: UUID, actor: User | None) -> None:
        if not self._deals.lock_awaiting_business(deal_id):
            self._db.rollback()
            return
        deal = self._deals.get_by_id(deal_id)
        if deal is None:
            self._db.rollback()
            return
        committed_user_ids = self._committed_user_ids(deal)
        self._deals.return_to_draft(deal_id)
        self._invitations.delete_for_deal(deal_id)
        self._db.commit()
        self._offers.withdraw(OTHER_KIND[kind], deal_id, actor)
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.DEAL_RETURNED_TO_DRAFT,
            entity_type=ENTITY_TYPE,
            entity_id=deal_id,
            metadata={"kind": kind.value},
        )
        for user_id in committed_user_ids:
            self._notifications.notify_deal_acceptance_cancelled(user_id, deal_id, deal.name)
        self._tell_creator_and_admin(kind, deal, actor)

    def _committed_user_ids(self, deal: Deal) -> set[UUID]:
        user_ids = set(self._invitations.accepted_user_ids(deal.id))
        if deal.participating_business is not None:
            user_ids.add(deal.participating_business.owner_id)
        return user_ids - {deal.created_by}

    def _tell_creator_and_admin(self, kind: OfferKind, deal: Deal, actor: User | None) -> None:
        village_id = self._deals.primary_village_id(deal.id)
        if kind == OfferKind.DEAL_PARTICIPATION:
            self._notifications.notify_no_business_accepted(deal.created_by, deal.id, deal.name)
            if village_id is not None:
                self._escalations.raise_for_deal_participation(
                    deal.id, deal.name, village_id, actor
                )
            return
        self._notifications.notify_deal_returned_to_draft(deal.created_by, deal.id, deal.name)
        if village_id is not None:
            self._escalations.raise_for_deal_publication(deal.id, deal.name, village_id, actor)
