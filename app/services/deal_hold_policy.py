from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, NotFoundError
from app.core.messages import DealMessages
from app.core.permissions import PermissionName, RoleName
from app.models.deal import Deal
from app.models.deal_hold import DealHold
from app.models.deal_invitation import DealInvitationStatus
from app.models.user import User
from app.repositories.deal_invitation_repository import DealInvitationRepository
from app.repositories.role_repository import RoleRepository
from app.services.authorization_service import granting_role, has_any_permission, has_permission
from app.services.deal_access_policy import DealAccessPolicy

HOLD_HISTORY_PERMISSIONS = (PermissionName.DEAL_HOLD_ANY, PermissionName.DEAL_VIEW_ANY)


class DealHoldPolicy:
    def __init__(self, db: Session) -> None:
        self._invitations = DealInvitationRepository(db)
        self._roles = RoleRepository(db)
        self._access = DealAccessPolicy(db)

    def holder_role_name(self, deal: Deal, actor: User) -> str:
        admin_role = granting_role(actor, PermissionName.DEAL_HOLD_ANY)
        if admin_role is not None:
            return admin_role.name
        if self._accepted(deal, actor):
            return self._accepted_role_name(deal, actor)
        raise self._denied(deal, actor, DealMessages.CANNOT_HOLD)

    def ensure_can_release(self, deal: Deal, hold: DealHold | None, actor: User) -> None:
        if has_permission(actor, PermissionName.DEAL_HOLD_ANY):
            return
        if hold is not None and hold.held_by == actor.id:
            return
        if hold is None and self._accepted(deal, actor):
            return
        raise self._denied(deal, actor, DealMessages.CANNOT_RELEASE_HOLD)

    def ensure_can_view_history(self, deal: Deal, actor: User) -> None:
        if deal.created_by == actor.id or has_any_permission(actor, HOLD_HISTORY_PERMISSIONS):
            return
        if deal.business is not None and deal.business.owner_id == actor.id:
            return
        if self._accepted(deal, actor):
            return
        raise self._denied(deal, actor, DealMessages.NOT_OWNER)

    def _accepted(self, deal: Deal, actor: User) -> bool:
        invitation = self._invitations.get_for_user(deal.id, actor.id)
        return invitation is not None and invitation.status == DealInvitationStatus.ACCEPTED

    def _accepted_role_name(self, deal: Deal, actor: User) -> str:
        invitation = self._invitations.get_for_user(deal.id, actor.id)
        role = self._roles.get_by_id(invitation.role_id) if invitation is not None else None
        return role.name if role is not None else RoleName.PROMOTER

    def _denied(self, deal: Deal, actor: User, message: str) -> Exception:
        if self._access.can_view(deal, actor):
            return AuthorizationError(message)
        return NotFoundError(DealMessages.NOT_FOUND)
