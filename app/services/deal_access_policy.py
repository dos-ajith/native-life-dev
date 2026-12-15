from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError
from app.core.messages import DealMessages
from app.core.permissions import PermissionName
from app.models.deal import Deal, DealStatus
from app.models.deal_invitation import DealInvitationStatus
from app.models.offer import OfferKind
from app.models.user import User
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.deal_participant_repository import DealParticipantRepository
from app.repositories.deal_repository import DealRepository
from app.repositories.offer_repository import OfferRepository
from app.repositories.user_native_place_repository import UserNativePlaceRepository
from app.services.authorization_service import has_permission
from app.services.deal_expiry_service import deal_clock_now


def get_deal(deals: DealRepository, deal_id: UUID) -> Deal:
    deal = deals.get_by_id(deal_id)
    if deal is None:
        raise NotFoundError(DealMessages.NOT_FOUND)
    return deal


def ensure_draft(deal: Deal) -> None:
    if deal.status != DealStatus.DRAFT:
        raise ConflictError(DealMessages.NOT_DRAFT)


def is_participating_owner(deal: Deal, user: User) -> bool:
    business = deal.participating_business
    return business is not None and business.owner_id == user.id


class DealAccessPolicy:
    def __init__(self, db: Session) -> None:
        self._deals = DealRepository(db)
        self._invitations = DealInvitationRepository(db)
        self._offers = OfferRepository(db)
        self._participants = DealParticipantRepository(db)
        self._places = UserNativePlaceRepository(db)

    def ensure_can_view(self, deal: Deal, viewer: User) -> None:
        if not self.can_view(deal, viewer):
            raise NotFoundError(DealMessages.NOT_FOUND)

    def ensure_owner(self, deal: Deal, actor: User) -> None:
        if deal.created_by == actor.id:
            return
        if self.can_view(deal, actor):
            raise AuthorizationError(DealMessages.NOT_OWNER)
        raise NotFoundError(DealMessages.NOT_FOUND)

    def ensure_can_list_participants(self, deal: Deal, actor: User) -> None:
        if deal.created_by == actor.id or has_permission(actor, PermissionName.DEAL_VIEW_ANY):
            return
        if self.can_view(deal, actor):
            raise AuthorizationError(DealMessages.NOT_OWNER)
        raise NotFoundError(DealMessages.NOT_FOUND)

    def ensure_can_unpublish(self, deal: Deal, actor: User) -> None:
        if deal.created_by == actor.id or has_permission(actor, PermissionName.DEAL_UNPUBLISH_ANY):
            return
        if self.can_view(deal, actor):
            raise AuthorizationError(DealMessages.NOT_OWNER)
        raise NotFoundError(DealMessages.NOT_FOUND)

    def ensure_not_publisher(self, deal: Deal, actor: User) -> None:
        if deal.created_by == actor.id:
            raise AuthorizationError(DealMessages.CANNOT_JOIN_OWN)
        if deal.business is not None and deal.business.owner_id == actor.id:
            raise AuthorizationError(DealMessages.CANNOT_JOIN_OWN)
        invitation = self._invitations.get_for_user(deal.id, actor.id)
        if invitation is not None and invitation.status == DealInvitationStatus.ACCEPTED:
            raise AuthorizationError(DealMessages.CANNOT_JOIN_ACCEPTED)

    def can_view(self, deal: Deal, viewer: User) -> bool:
        if deal.created_by == viewer.id or has_permission(viewer, PermissionName.DEAL_VIEW_ANY):
            return True
        if deal.business is not None and deal.business.owner_id == viewer.id:
            return True
        if is_participating_owner(deal, viewer):
            return True
        if self._is_asked_to_participate(deal, viewer):
            return True
        if self._is_participating_invitee(deal, viewer):
            return True
        if deal.status == DealStatus.ON_HOLD and self._participants.exists(deal.id, viewer.id):
            return True
        village_ids = [place.village_id for place in self._places.list_hierarchy(viewer.id)]
        return self._deals.is_published_visible_in(deal.id, village_ids, deal_clock_now())

    def _is_asked_to_participate(self, deal: Deal, viewer: User) -> bool:
        offer = self._offers.get_pending(OfferKind.DEAL_PARTICIPATION, deal.id)
        return offer is not None and offer.candidate_id == viewer.id

    def _is_participating_invitee(self, deal: Deal, viewer: User) -> bool:
        offer = self._offers.get_pending(OfferKind.DEAL_PUBLICATION, deal.id)
        if offer is not None and offer.candidate_id == viewer.id:
            return True
        invitation = self._invitations.get_for_user(deal.id, viewer.id)
        if invitation is None:
            return False
        if invitation.status == DealInvitationStatus.ACCEPTED:
            return True
        if invitation.status != DealInvitationStatus.INVITED:
            return False
        if deal.status != DealStatus.PENDING_ACCEPTANCE:
            return False
        return self._invitations.is_eligible(deal.id, deal.created_by, viewer.id)
