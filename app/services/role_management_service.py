from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import AuthorizationError, BusinessRuleError, NotFoundError
from app.core.messages import RoleManagementMessages
from app.core.permissions import VERIFIED_ACCOUNT_ROLE_SLUGS, PermissionName, RoleSlug
from app.core.timezone import app_now
from app.models.role import Role
from app.models.user import User
from app.repositories.role_management_repository import RoleManagementRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.role_upgrade_request_repository import RoleUpgradeRequestRepository
from app.repositories.user_repository import UserRepository
from app.repositories.user_role_assignment_repository import UserRoleAssignmentRepository
from app.schemas.pagination import PaginationParams
from app.schemas.role import RoleSummary
from app.schemas.role_management import (
    RoleDowngradeInput,
    RoleDowngradeRead,
    RoleManagedUserRead,
    RoleManagementListQuery,
    RoleUpgradeInput,
)
from app.services.activity_log_service import ActivityLogService
from app.services.authorization_service import has_permission
from app.services.delivery_partner_exit import DeliveryPartnerExit
from app.services.notification_service import NotificationService
from app.services.partner_statement_service import PartnerStatementService
from app.services.payout_service import PayoutService
from app.services.role_downgrade_guard import RoleDowngradeGuard
from app.services.role_management_scope import (
    RoleManagementScope,
    holds_admin_role,
    is_village_scoped,
)

ENTITY_TYPE = "user"
SOURCE_METADATA = "role_management"


def _held_role(user: User) -> Role | None:
    return next(
        (role for role in user.approved_roles if role.slug in VERIFIED_ACCOUNT_ROLE_SLUGS), None
    )


def _pending_role(user: User) -> Role | None:
    approved = {role.id for role in user.approved_roles}
    return next((role for role in user.roles if role.id not in approved), None)


class RoleManagementService:
    def __init__(self, db: Session) -> None:
        self._db = db
        self._repository = RoleManagementRepository(db)
        self._roles = RoleRepository(db)
        self._users = UserRepository(db)
        self._assignments = UserRoleAssignmentRepository(db)
        self._requests = RoleUpgradeRequestRepository(db)
        self._scope = RoleManagementScope(db)
        self._guard = RoleDowngradeGuard(db)
        self._partner_exit = DeliveryPartnerExit(db)
        self._payouts = PayoutService(db)
        self._statements = PartnerStatementService(db)
        self._notifications = NotificationService(db)
        self._activity_logs = ActivityLogService(db)

    def list_users(
        self, query: RoleManagementListQuery, params: PaginationParams, actor: User
    ) -> tuple[list[RoleManagedUserRead], int]:
        scoped = is_village_scoped(actor)
        village_limit = self._scope.village_of(actor) if scoped else None
        users, total = self._repository.search(query, village_limit, scoped, params)
        villages = self._repository.primary_village_names([user.id for user in users])
        return [self._read(user, villages.get(user.id), actor) for user in users], total

    def upgrade(self, user_id: UUID, payload: RoleUpgradeInput, actor: User) -> RoleManagedUserRead:
        user = self._target(user_id, actor)
        role = self._roles.get_by_id(payload.role_id)
        if role is None or role.slug not in VERIFIED_ACCOUNT_ROLE_SLUGS:
            raise BusinessRuleError(RoleManagementMessages.ROLE_NOT_UPGRADABLE)
        if not self._scope.allows_role(actor, role.slug):
            raise AuthorizationError(RoleManagementMessages.ROLE_OUT_OF_SCOPE)
        if _held_role(user) is not None:
            raise BusinessRuleError(RoleManagementMessages.ALREADY_HAS_ROLE)
        role_id, role_name = role.id, role.name
        user.roles = [role]
        self._users.stage(user)
        assignment = self._assignments.get_for_update(user.id, role_id)
        assert assignment is not None
        assignment.verified_at = app_now()
        self._requests.cancel_pending_for_user(user.id)
        self._db.commit()
        self._log(actor, ActivityAction.ROLE_ASSIGNED, user, role_id, role_name, payload.note)
        self._notifications.notify_role_upgraded(user.id, actor, role_name)
        return self._read(user, self._village_of(user), actor)

    def downgrade(
        self, user_id: UUID, payload: RoleDowngradeInput, actor: User
    ) -> RoleDowngradeRead:
        user = self._target(user_id, actor)
        held = _held_role(user)
        if held is None:
            raise BusinessRuleError(RoleManagementMessages.NOTHING_TO_DOWNGRADE)
        if not self._scope.allows_role(actor, held.slug):
            raise AuthorizationError(RoleManagementMessages.ROLE_OUT_OF_SCOPE)
        partner = held.slug == RoleSlug.DELIVERY_PARTNER
        if partner and not has_permission(
            actor, PermissionName.ROLE_MANAGEMENT_DOWNGRADE_DELIVERY_PARTNER
        ):
            raise AuthorizationError(RoleManagementMessages.PARTNER_DOWNGRADE_FORBIDDEN)
        if partner:
            self._partner_exit.stage(user.id, RoleManagementMessages.OPEN_PARTNER_JOB)
        self._guard.ensure_clear(user, held.slug)
        individual = self._roles.get_by_slug(RoleSlug.INDIVIDUAL_USER)
        assert individual is not None
        role_id, role_name = held.id, held.name
        user.roles = [individual]
        self._requests.cancel_pending_for_user(user.id)
        payout = self._payouts.stage_partner_final(user.id, actor) if partner else None
        self._users.save(user)
        self._log(actor, ActivityAction.ROLE_REMOVED, user, role_id, role_name, payload.reason)
        final_payout = self._payouts.announce_created(payout, actor) if payout else None
        self._notifications.notify_role_downgraded(user.id, actor, role_name, payload.reason)
        if partner:
            self._partner_exit.finish(user.id, actor)
        return RoleDowngradeRead(
            **self._read(user, self._village_of(user), actor).model_dump(),
            final_payout=final_payout,
            amount_owed=self._statements.statement(user).amount_to_pay if partner else None,
        )

    def _target(self, user_id: UUID, actor: User) -> User:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise NotFoundError(RoleManagementMessages.USER_NOT_FOUND)
        if user.id == actor.id:
            raise AuthorizationError(RoleManagementMessages.OWN_ROLE)
        if holds_admin_role(user):
            raise AuthorizationError(RoleManagementMessages.ADMIN_ROLE_PROTECTED)
        if not self._scope.covers(actor, user):
            raise NotFoundError(RoleManagementMessages.USER_NOT_FOUND)
        return user

    def _village_of(self, user: User) -> tuple[UUID, str] | None:
        return self._repository.primary_village_names([user.id]).get(user.id)

    def _log(
        self,
        actor: User,
        action: str,
        user: User,
        role_id: UUID,
        role_name: str,
        note: str | None,
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=user.id,
            metadata={
                "role_id": str(role_id),
                "role_name": role_name,
                "source": SOURCE_METADATA,
                "note": note,
            },
        )

    def _read(
        self, user: User, village: tuple[UUID, str] | None, actor: User
    ) -> RoleManagedUserRead:
        held = _held_role(user)
        pending = _pending_role(user)
        current = held or next(iter(user.approved_roles), None)
        assignment = next(
            (item for item in user.role_assignments if current and item.role_id == current.id),
            None,
        )
        return RoleManagedUserRead(
            id=user.id,
            first_name=user.first_name,
            last_name=user.last_name,
            email=user.email,
            phone=user.phone,
            status=user.status,
            role=RoleSummary.model_validate(current) if current else None,
            pending_role=RoleSummary.model_validate(pending) if pending else None,
            village_id=village[0] if village else None,
            village_name=village[1] if village else None,
            role_assigned_at=assignment.assigned_at if assignment else None,
            can_upgrade=self._can_upgrade(user, held, actor),
            can_downgrade=self._can_downgrade(user, held, actor),
        )

    def _can_upgrade(self, user: User, held: Role | None, actor: User) -> bool:
        return (
            held is None
            and has_permission(actor, PermissionName.ROLE_MANAGEMENT_UPGRADE)
            and self._scope.covers(actor, user)
        )

    def _can_downgrade(self, user: User, held: Role | None, actor: User) -> bool:
        if held is None or not has_permission(actor, PermissionName.ROLE_MANAGEMENT_DOWNGRADE):
            return False
        if held.slug == RoleSlug.DELIVERY_PARTNER and not has_permission(
            actor, PermissionName.ROLE_MANAGEMENT_DOWNGRADE_DELIVERY_PARTNER
        ):
            return False
        return self._scope.allows_role(actor, held.slug) and self._scope.covers(actor, user)
