from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from app.api.deps import DbSessionDep, PaginationDep, require_permission
from app.core.messages import VerificationReviewMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.seller_verification import SellerVerificationStatus
from app.models.user import User
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.schemas.verification_review import (
    SellerVerificationReviewRead,
    VerificationChangeRequest,
)
from app.services.verification_review_reader import file_of, seller_reviews
from app.services.verification_review_service import (
    SELLER_VERIFICATION,
    VerificationReviewService,
)

router = APIRouter(
    prefix="/admin/seller-verifications", tags=[ApiTag.ADMIN_SELLER_VERIFICATION_REVIEW]
)

VerificationReviewerDep = Annotated[
    User, Depends(require_permission(PermissionName.SELLER_VERIFICATION_REVIEW))
]


@router.get("", response_model=SuccessResponse[Page[SellerVerificationReviewRead]])
def list_seller_verifications(
    db: DbSessionDep,
    reviewer: VerificationReviewerDep,
    params: PaginationDep,
    status: SellerVerificationStatus = SellerVerificationStatus.PENDING,
) -> SuccessResponse[Page[SellerVerificationReviewRead]]:
    items, total = VerificationReviewService(db, SELLER_VERIFICATION).list_for_review(
        status, params, reviewer
    )
    page = Page[SellerVerificationReviewRead].create(
        items=seller_reviews(db, items), total=total, params=params
    )
    return SuccessResponse(message=VerificationReviewMessages.LIST_RETRIEVED, data=page)


@router.get("/{verification_id}", response_model=SuccessResponse[SellerVerificationReviewRead])
def get_seller_verification(
    verification_id: UUID, db: DbSessionDep, reviewer: VerificationReviewerDep
) -> SuccessResponse[SellerVerificationReviewRead]:
    verification = VerificationReviewService(db, SELLER_VERIFICATION).get(verification_id, reviewer)
    return SuccessResponse(
        message=VerificationReviewMessages.RETRIEVED, data=seller_reviews(db, [verification])[0]
    )


@router.get("/{verification_id}/documents/{document_id}")
def download_seller_verification_document(
    verification_id: UUID,
    document_id: UUID,
    db: DbSessionDep,
    reviewer: VerificationReviewerDep,
) -> FileResponse:
    verification = VerificationReviewService(db, SELLER_VERIFICATION).get(verification_id, reviewer)
    document = file_of(verification, document_id)
    return FileResponse(
        path=document.storage_path, media_type=document.content_type, filename=document.file_name
    )


@router.post(
    "/{verification_id}/approve", response_model=SuccessResponse[SellerVerificationReviewRead]
)
def approve_seller_verification(
    verification_id: UUID, db: DbSessionDep, reviewer: VerificationReviewerDep
) -> SuccessResponse[SellerVerificationReviewRead]:
    verification = VerificationReviewService(db, SELLER_VERIFICATION).approve(
        verification_id, reviewer
    )
    return SuccessResponse(
        message=VerificationReviewMessages.APPROVED, data=seller_reviews(db, [verification])[0]
    )


@router.post(
    "/{verification_id}/request-change",
    response_model=SuccessResponse[SellerVerificationReviewRead],
)
def request_seller_verification_change(
    verification_id: UUID,
    payload: VerificationChangeRequest,
    db: DbSessionDep,
    reviewer: VerificationReviewerDep,
) -> SuccessResponse[SellerVerificationReviewRead]:
    verification = VerificationReviewService(db, SELLER_VERIFICATION).request_change(
        verification_id, payload.review_note, reviewer
    )
    return SuccessResponse(
        message=VerificationReviewMessages.CHANGE_REQUESTED,
        data=seller_reviews(db, [verification])[0],
    )
