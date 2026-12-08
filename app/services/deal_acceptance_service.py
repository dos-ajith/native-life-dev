from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
)
from app.core.messages import DealMessages
from app.core.permissions import RoleSlug
from app.models.deal import Deal, DealStatus
from app.models.deal_invitation import DealInvitation, DealInvitationStatus
from app.models.offer import Offer, OfferKind
from app.models.order import DeliveryOption
from app.models.user import User
from app.realtime.publisher import RealtimePublisher
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.deal_repository import DealRepository
from app.repositories.offer_repository import OfferRepository
from app.schemas.deal import DealInvitationRead, DealRead, ensure_delivery_options_valid
from app.schemas.pagination import PaginationParams
from app.services.activity_log_service import ActivityLogService
from app.services.deal_access_policy import get_deal
from app.services.deal_eligibility_service import DealEligibilityService
from app.services.deal_expiry_service import DealExpiryService, deal_clock_now
from app.services.deal_publication_search import DealPublicationSearch
from app.services.notification_service import NotificationService
from app.services.offer_service import OfferService

ENTITY_TYPE = "deal"
KIND = OfferKind.DEAL_PUBLICATION


class DealAcceptanceService:
    def __init__(self, db: Session, publisher: RealtimePublisher | None = None) -> None:
        self._db = db
        self._deals = DealRepository(db)
        self._invitations = DealInvitationRepository(db)
        self._offer_records = OfferRepository(db)
        self._offers = OfferService(db)
        self._search = DealPublicationSearch(db, publisher)
        self._eligibility = DealEligibilityService(db)
        self._expiry = DealExpiryService(db, publisher)
        self._notifications = NotificationService(db, publisher)
        self._activity_logs = ActivityLogService(db)

    def list_open(
        self, viewer: User, params: PaginationParams
    ) -> tuple[list[DealInvitationRead], int]:
        self._expiry.expire_overdue()
        now = deal_clock_now()
        offers = self._offer_records.list_pending_for_candidate(KIND, viewer.id, now)
        invitations = self._invitations.list_open_for_user(
            viewer.id, self._eligibility.accepting_role_ids(), now
        )
        deals = self._deals.get_by_ids(
            [offer.subject_id for offer in offers]
            + [invitation.deal_id for invitation in invitations]
        )
        items = [
            DealInvitationRead.from_offer(offer, deals[offer.subject_id], viewer)
            for offer in offers
        ] + [
            DealInvitationRead.from_invitation(invitation, deals[invitation.deal_id], viewer)
            for invitation in invitations
        ]
        start = (params.page - 1) * params.page_size
        return items[start : start + params.page_size], len(items)

    def list_accepted(
        self, viewer: User, status: DealStatus | None, params: PaginationParams
    ) -> tuple[list[DealRead], int]:
        self._expiry.expire_overdue()
        deals, total = self._deals.list_accepted_by(viewer.id, status, params)
        return [DealRead.from_deal(deal, viewer) for deal in deals], total

    def accept(
        self,
        deal_id: UUID,
        viewer: User,
        delivery_options: list[DeliveryOption] | None = None,
    ) -> DealRead:
        self._expiry.expire_overdue()
        deal = get_deal(self._deals, deal_id)
        offer = self._pending_offer_for(deal, viewer)
        promoter_role_id = self._promoter_role_id(viewer) if offer is not None else None
        if offer is None:
            self._ensure_invited(deal, viewer)
        change = self._delivery_option_change(deal, delivery_options)
        now = deal_clock_now()
        status = self._deals.record_acceptance(deal.id, now)
        if status is None:
            self._db.rollback()
            raise ConflictError(DealMessages.NOT_PENDING)
        if offer is None and not self._invitations.accept(deal.id, viewer.id, now):
            self._db.rollback()
            raise ConflictError(DealMessages.INVITATION_CLOSED)
        if promoter_role_id is not None:
            self._invitations.add_accepted(deal.id, viewer.id, promoter_role_id, now)
        published = status == DealStatus.PUBLISHED
        if published:
            self._invitations.close_open([deal.id])
        if change is not None:
            deal.delivery_options = change["to"]
        if offer is not None:
            self._offers.accept(KIND, deal.id, viewer)
        else:
            self._db.commit()
        self._log(viewer, ActivityAction.DEAL_ACCEPTED, deal.id)
        if change is not None:
            self._log(viewer, ActivityAction.DEAL_DELIVERY_OPTIONS_CHANGED, deal.id, change)
        if published:
            self._log(viewer, ActivityAction.DEAL_PUBLISHED, deal.id)
            self._notifications.notify_deal_published(deal.created_by, viewer, deal.id, deal.name)
        return DealRead.from_deal(get_deal(self._deals, deal.id), viewer)

    def decline(self, deal_id: UUID, viewer: User) -> None:
        self._expiry.expire_overdue()
        deal = get_deal(self._deals, deal_id)
        if self._pending_offer_for(deal, viewer) is not None:
            self._search.decline(deal.id, viewer)
        else:
            self._ensure_invited(deal, viewer)
            if not self._invitations.decline(deal.id, viewer.id, deal_clock_now()):
                self._db.rollback()
                raise ConflictError(DealMessages.INVITATION_CLOSED)
            self._db.commit()
        self._log(viewer, ActivityAction.DEAL_DECLINED, deal.id)

    def _pending_offer_for(self, deal: Deal, viewer: User) -> Offer | None:
        offer = self._offer_records.get_pending(KIND, deal.id)
        if offer is None:
            return None
        if offer.candidate_id != viewer.id:
            raise NotFoundError(DealMessages.INVITATION_NOT_FOUND)
        if deal.status != DealStatus.PENDING_ACCEPTANCE:
            raise ConflictError(DealMessages.NOT_PENDING)
        return offer

    def _ensure_invited(self, deal: Deal, viewer: User) -> None:
        invitation = self._invitations.get_for_user(deal.id, viewer.id)
        if invitation is None:
            raise NotFoundError(DealMessages.INVITATION_NOT_FOUND)
        self._ensure_open(deal, invitation)
        role_ids = self._eligibility.accepting_role_ids()
        if not self._eligibility.is_eligible(deal, viewer, role_ids):
            raise AuthorizationError(DealMessages.NOT_ELIGIBLE)

    @staticmethod
    def _promoter_role_id(viewer: User) -> UUID:
        role_id = next(
            (role.id for role in viewer.approved_roles if role.slug == RoleSlug.PROMOTER), None
        )
        if role_id is None:
            raise AuthorizationError(DealMessages.NOT_ELIGIBLE)
        return role_id

    @staticmethod
    def _delivery_option_change(
        deal: Deal, options: list[DeliveryOption] | None
    ) -> dict[str, list[str]] | None:
        if options is None:
            return None
        try:
            ensure_delivery_options_valid(options, deal.pickup_location)
        except ValueError as exc:
            raise BusinessRuleError(str(exc)) from exc
        current = list(deal.delivery_options)
        chosen = [option.value for option in options]
        return None if set(chosen) == set(current) else {"from": current, "to": chosen}

    @staticmethod
    def _ensure_open(deal: Deal, invitation: DealInvitation) -> None:
        if invitation.status != DealInvitationStatus.INVITED:
            raise ConflictError(DealMessages.INVITATION_CLOSED)
        if deal.status != DealStatus.PENDING_ACCEPTANCE:
            raise ConflictError(DealMessages.NOT_PENDING)

    def _log(
        self,
        actor: User,
        action: str,
        deal_id: UUID,
        metadata: dict[str, list[str]] | None = None,
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=deal_id,
            metadata=metadata,
        )
