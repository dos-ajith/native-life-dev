from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from app.api.deps import DbSessionDep, require_permission
from app.core.messages import VerificationDocumentMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.models.verification_document_requirement import VerificationPurpose
from app.schemas.response import SuccessResponse
from app.schemas.verification_document import (
    VerificationDocumentAdminRead,
    VerificationDocumentCreate,
    VerificationDocumentUpdate,
)
from app.services.verification_document_service import VerificationDocumentService

router = APIRouter(
    prefix="/admin/verification-documents/{purpose}",
    tags=[ApiTag.ADMIN_VERIFICATION_DOCUMENTS],
)

DocumentManagerDep = Annotated[
    User, Depends(require_permission(PermissionName.ACCOUNT_ROLE_DOCUMENT_MANAGE))
]


@router.get("", response_model=SuccessResponse[list[VerificationDocumentAdminRead]])
def list_verification_documents(
    purpose: VerificationPurpose, db: DbSessionDep, _: DocumentManagerDep
) -> SuccessResponse[list[VerificationDocumentAdminRead]]:
    documents = VerificationDocumentService(db).list_for(purpose)
    return SuccessResponse(
        message=VerificationDocumentMessages.LIST_RETRIEVED,
        data=[VerificationDocumentAdminRead.model_validate(item) for item in documents],
    )


@router.post(
    "",
    response_model=SuccessResponse[VerificationDocumentAdminRead],
    status_code=status.HTTP_201_CREATED,
)
def create_verification_document(
    purpose: VerificationPurpose,
    payload: VerificationDocumentCreate,
    db: DbSessionDep,
    actor: DocumentManagerDep,
) -> SuccessResponse[VerificationDocumentAdminRead]:
    document = VerificationDocumentService(db).create(purpose, payload, actor)
    return SuccessResponse(
        message=VerificationDocumentMessages.CREATED,
        data=VerificationDocumentAdminRead.model_validate(document),
    )


@router.patch("/{document_id}", response_model=SuccessResponse[VerificationDocumentAdminRead])
def update_verification_document(
    purpose: VerificationPurpose,
    document_id: UUID,
    payload: VerificationDocumentUpdate,
    db: DbSessionDep,
    actor: DocumentManagerDep,
) -> SuccessResponse[VerificationDocumentAdminRead]:
    document = VerificationDocumentService(db).update(purpose, document_id, payload, actor)
    return SuccessResponse(
        message=VerificationDocumentMessages.UPDATED,
        data=VerificationDocumentAdminRead.model_validate(document),
    )


@router.delete("/{document_id}", response_model=SuccessResponse[None])
def delete_verification_document(
    purpose: VerificationPurpose, document_id: UUID, db: DbSessionDep, actor: DocumentManagerDep
) -> SuccessResponse[None]:
    VerificationDocumentService(db).delete(purpose, document_id, actor)
    return SuccessResponse(message=VerificationDocumentMessages.DELETED, data=None)
