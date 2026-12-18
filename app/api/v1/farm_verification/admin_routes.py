from uuid import UUID

from fastapi import APIRouter
from fastapi.responses import FileResponse

from app.api.deps import DbSessionDep, PaginationDep
from app.api.v1.seller_verification.admin_routes import VerificationReviewerDep
from app.core.messages import VerificationReviewMessages
from app.core.openapi_tags import ApiTag
from app.models.seller_verification import SellerVerificationStatus
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.schemas.verification_review import FarmVerificationReviewRead, VerificationChangeRequest
from app.services.verification_review_reader import farm_review, file_of
from app.services.verification_review_service import FARM_VERIFICATION, VerificationReviewService

router = APIRouter(prefix="/admin/farm-verifications", tags=[ApiTag.ADMIN_FARM_VERIFICATION_REVIEW])


@router.get("", response_model=SuccessResponse[Page[FarmVerificationReviewRead]])
def list_farm_verifications(
    db: DbSessionDep,
    reviewer: VerificationReviewerDep,
    params: PaginationDep,
    status: SellerVerificationStatus = SellerVerificationStatus.PENDING,
) -> SuccessResponse[Page[FarmVerificationReviewRead]]:
    items, total = VerificationReviewService(db, FARM_VERIFICATION).list_for_review(
        status, params, reviewer
    )
    page = Page[FarmVerificationReviewRead].create(
        items=[farm_review(item) for item in items], total=total, params=params
    )
    return SuccessResponse(message=VerificationReviewMessages.LIST_RETRIEVED, data=page)


@router.get("/{verification_id}", response_model=SuccessResponse[FarmVerificationReviewRead])
def get_farm_verification(
    verification_id: UUID, db: DbSessionDep, reviewer: VerificationReviewerDep
) -> SuccessResponse[FarmVerificationReviewRead]:
    verification = VerificationReviewService(db, FARM_VERIFICATION).get(verification_id, reviewer)
    return SuccessResponse(
        message=VerificationReviewMessages.RETRIEVED, data=farm_review(verification)
    )


@router.get("/{verification_id}/files/{file_id}")
def download_farm_verification_file(
    verification_id: UUID, file_id: UUID, db: DbSessionDep, reviewer: VerificationReviewerDep
) -> FileResponse:
    verification = VerificationReviewService(db, FARM_VERIFICATION).get(verification_id, reviewer)
    file = file_of(verification, file_id)
    return FileResponse(
        path=file.storage_path, media_type=file.content_type, filename=file.file_name
    )


@router.post(
    "/{verification_id}/approve", response_model=SuccessResponse[FarmVerificationReviewRead]
)
def approve_farm_verification(
    verification_id: UUID, db: DbSessionDep, reviewer: VerificationReviewerDep
) -> SuccessResponse[FarmVerificationReviewRead]:
    verification = VerificationReviewService(db, FARM_VERIFICATION).approve(
        verification_id, reviewer
    )
    return SuccessResponse(
        message=VerificationReviewMessages.APPROVED, data=farm_review(verification)
    )


@router.post(
    "/{verification_id}/request-change",
    response_model=SuccessResponse[FarmVerificationReviewRead],
)
def request_farm_verification_change(
    verification_id: UUID,
    payload: VerificationChangeRequest,
    db: DbSessionDep,
    reviewer: VerificationReviewerDep,
) -> SuccessResponse[FarmVerificationReviewRead]:
    verification = VerificationReviewService(db, FARM_VERIFICATION).request_change(
        verification_id, payload.review_note, reviewer
    )
    return SuccessResponse(
        message=VerificationReviewMessages.CHANGE_REQUESTED, data=farm_review(verification)
    )
