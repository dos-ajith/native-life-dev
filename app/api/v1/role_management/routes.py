from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from app.api.deps import DbSessionDep, PaginationDep, require_permission
from app.core.messages import RoleManagementMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.schemas.role_management import (
    RoleDowngradeInput,
    RoleDowngradeRead,
    RoleManagedUserRead,
    RoleManagementListQuery,
    RoleUpgradeInput,
)
from app.services.role_management_service import RoleManagementService

router = APIRouter(prefix="/admin/role-management", tags=[ApiTag.ADMIN_ROLE_MANAGEMENT])

RoleManagementViewDep = Annotated[
    User, Depends(require_permission(PermissionName.ROLE_MANAGEMENT_VIEW))
]
RoleManagementUpgradeDep = Annotated[
    User, Depends(require_permission(PermissionName.ROLE_MANAGEMENT_UPGRADE))
]
RoleManagementDowngradeDep = Annotated[
    User, Depends(require_permission(PermissionName.ROLE_MANAGEMENT_DOWNGRADE))
]


@router.get("/users", response_model=SuccessResponse[Page[RoleManagedUserRead]])
def list_role_managed_users(
    db: DbSessionDep,
    actor: RoleManagementViewDep,
    params: PaginationDep,
    query: Annotated[RoleManagementListQuery, Query()],
) -> SuccessResponse[Page[RoleManagedUserRead]]:
    items, total = RoleManagementService(db).list_users(query, params, actor)
    return SuccessResponse(
        message=RoleManagementMessages.LIST_RETRIEVED,
        data=Page[RoleManagedUserRead].create(items=items, total=total, params=params),
    )


@router.post("/users/{user_id}/upgrade", response_model=SuccessResponse[RoleManagedUserRead])
def upgrade_user_role(
    user_id: UUID,
    payload: RoleUpgradeInput,
    db: DbSessionDep,
    actor: RoleManagementUpgradeDep,
) -> SuccessResponse[RoleManagedUserRead]:
    user = RoleManagementService(db).upgrade(user_id, payload, actor)
    return SuccessResponse(message=RoleManagementMessages.UPGRADED, data=user)


@router.post("/users/{user_id}/downgrade", response_model=SuccessResponse[RoleDowngradeRead])
def downgrade_user_role(
    user_id: UUID,
    payload: RoleDowngradeInput,
    db: DbSessionDep,
    actor: RoleManagementDowngradeDep,
) -> SuccessResponse[RoleDowngradeRead]:
    user = RoleManagementService(db).downgrade(user_id, payload, actor)
    return SuccessResponse(message=RoleManagementMessages.DOWNGRADED, data=user)
