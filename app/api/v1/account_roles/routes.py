from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, UploadFile, status

from app.api.deps import (
    CurrentActiveUserDep,
    DbSessionDep,
    KeyedDocumentsDep,
    SettingsDep,
    require_permission,
)
from app.api.v1.account_roles.descriptions import (
    KEYED_RESUBMIT_DESCRIPTION,
    KEYED_UPLOAD_DESCRIPTION,
)
from app.core.messages import AccountRoleMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.account_role import (
    AccountRoleRead,
    AccountRoleVerificationRead,
    SelectableAccountRoleRead,
)
from app.schemas.response import SuccessResponse
from app.schemas.role_upgrade_request import RoleUpgradeRequestRead
from app.services.account_role_service import AccountRoleService
from app.services.account_role_status_service import requires_verification
from app.services.account_verification_document_service import (
    AccountVerificationDocumentService,
)
from app.services.role_document_service import RoleDocumentService
from app.services.role_document_uploads import VerificationUploads

router = APIRouter(prefix="/account-roles", tags=[ApiTag.ACCOUNT_ROLE])
me_router = APIRouter(prefix="/users/me/account-role", tags=[ApiTag.ACCOUNT_ROLE])

VerificationSubmitDep = Annotated[
    User, Depends(require_permission(PermissionName.ROLE_UPGRADE_REQUEST_CREATE))
]


@router.get("", response_model=SuccessResponse[list[SelectableAccountRoleRead]])
def list_account_roles(
    db: DbSessionDep, settings: SettingsDep
) -> SuccessResponse[list[SelectableAccountRoleRead]]:
    roles = AccountRoleService(db, settings).list_selectable()
    documents = RoleDocumentService(db).for_roles(roles)
    return SuccessResponse(
        message=AccountRoleMessages.LIST_RETRIEVED,
        data=[
            SelectableAccountRoleRead(
                id=role.id,
                name=role.name,
                slug=role.slug,
                requires_verification=requires_verification(role.slug),
                documents=documents[role.id],
            )
            for role in roles
        ],
    )


@me_router.get("", response_model=SuccessResponse[AccountRoleRead | None])
def get_my_account_role(
    db: DbSessionDep, settings: SettingsDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[AccountRoleRead | None]:
    account_role = AccountRoleService(db, settings).current(current_user)
    return SuccessResponse(message=AccountRoleMessages.RETRIEVED, data=account_role)


@me_router.put(
    "",
    response_model=SuccessResponse[AccountRoleRead | None],
    description=KEYED_UPLOAD_DESCRIPTION,
)
def select_my_account_role(
    db: DbSessionDep,
    settings: SettingsDep,
    current_user: CurrentActiveUserDep,
    keyed: KeyedDocumentsDep,
    role_id: Annotated[UUID, Form()],
    document: Annotated[UploadFile | None, File()] = None,
) -> SuccessResponse[AccountRoleRead | None]:
    uploads = VerificationUploads(legacy=document, keyed=keyed)
    selection = AccountRoleService(db, settings).select(current_user, role_id, uploads)
    return SuccessResponse(message=AccountRoleMessages.SELECTED, data=selection.account_role)


@me_router.post(
    "/verification",
    response_model=SuccessResponse[RoleUpgradeRequestRead],
    status_code=status.HTTP_201_CREATED,
    description=KEYED_RESUBMIT_DESCRIPTION,
)
def submit_my_account_role_verification(
    db: DbSessionDep,
    settings: SettingsDep,
    actor: VerificationSubmitDep,
    keyed: KeyedDocumentsDep,
    document: Annotated[UploadFile | None, File()] = None,
) -> SuccessResponse[RoleUpgradeRequestRead]:
    uploads = VerificationUploads(legacy=document, keyed=keyed)
    request = AccountRoleService(db, settings).submit_verification(actor, uploads)
    return SuccessResponse(
        message=AccountRoleMessages.VERIFICATION_SUBMITTED,
        data=RoleUpgradeRequestRead.model_validate(request),
    )


@me_router.get("/verification", response_model=SuccessResponse[AccountRoleVerificationRead])
def get_my_account_role_verification(
    db: DbSessionDep, settings: SettingsDep, current_user: CurrentActiveUserDep
) -> SuccessResponse[AccountRoleVerificationRead]:
    overview = AccountVerificationDocumentService(db, settings).overview(current_user)
    return SuccessResponse(message=AccountRoleMessages.VERIFICATION_RETRIEVED, data=overview)


@me_router.put(
    "/verification/document",
    response_model=SuccessResponse[AccountRoleVerificationRead],
    description=KEYED_RESUBMIT_DESCRIPTION,
)
def replace_my_account_role_verification_document(
    db: DbSessionDep,
    settings: SettingsDep,
    actor: VerificationSubmitDep,
    keyed: KeyedDocumentsDep,
    document: Annotated[UploadFile | None, File()] = None,
) -> SuccessResponse[AccountRoleVerificationRead]:
    uploads = VerificationUploads(legacy=document, keyed=keyed)
    overview = AccountVerificationDocumentService(db, settings).replace_document(actor, uploads)
    return SuccessResponse(message=AccountRoleMessages.VERIFICATION_DOCUMENT_UPDATED, data=overview)
