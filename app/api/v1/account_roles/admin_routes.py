from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import DbSessionDep, require_permission
from app.core.messages import RoleDocumentMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.response import SuccessResponse
from app.schemas.role_document import RoleDocumentAdminRead, RoleDocumentCreate, RoleDocumentUpdate
from app.services.role_document_service import RoleDocumentService

router = APIRouter(
    prefix="/admin/account-roles/{role_id}/documents", tags=[ApiTag.ADMIN_ACCOUNT_ROLE_DOCUMENTS]
)

RoleDocumentManageDep = Annotated[
    User, Depends(require_permission(PermissionName.ACCOUNT_ROLE_DOCUMENT_MANAGE))
]


@router.get("", response_model=SuccessResponse[list[RoleDocumentAdminRead]])
def list_role_documents(
    role_id: UUID, db: DbSessionDep, _: RoleDocumentManageDep
) -> SuccessResponse[list[RoleDocumentAdminRead]]:
    documents = RoleDocumentService(db).list_for_role(role_id)
    return SuccessResponse(
        message=RoleDocumentMessages.LIST_RETRIEVED,
        data=[RoleDocumentAdminRead.model_validate(item) for item in documents],
    )


@router.post(
    "",
    response_model=SuccessResponse[RoleDocumentAdminRead],
    status_code=status.HTTP_201_CREATED,
)
def create_role_document(
    role_id: UUID, payload: RoleDocumentCreate, db: DbSessionDep, actor: RoleDocumentManageDep
) -> SuccessResponse[RoleDocumentAdminRead]:
    document = RoleDocumentService(db).create(role_id, payload, actor)
    return SuccessResponse(
        message=RoleDocumentMessages.CREATED, data=RoleDocumentAdminRead.model_validate(document)
    )


@router.patch("/{document_id}", response_model=SuccessResponse[RoleDocumentAdminRead])
def update_role_document(
    role_id: UUID,
    document_id: UUID,
    payload: RoleDocumentUpdate,
    db: DbSessionDep,
    actor: RoleDocumentManageDep,
) -> SuccessResponse[RoleDocumentAdminRead]:
    document = RoleDocumentService(db).update(role_id, document_id, payload, actor)
    return SuccessResponse(
        message=RoleDocumentMessages.UPDATED, data=RoleDocumentAdminRead.model_validate(document)
    )


@router.delete("/{document_id}", response_model=SuccessResponse[None])
def delete_role_document(
    role_id: UUID, document_id: UUID, db: DbSessionDep, actor: RoleDocumentManageDep
) -> SuccessResponse[None]:
    RoleDocumentService(db).delete(role_id, document_id, actor)
    return SuccessResponse(message=RoleDocumentMessages.DELETED, data=None)
