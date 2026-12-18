from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import DbSessionDep, SettingsDep
from app.api.v1.deals.permissions import DealCreateDep
from app.api.v1.seller_verification.submission_form import (
    SUBMISSION_DESCRIPTION,
    VerificationSubmissionDep,
)
from app.core.messages import SellerVerificationMessages
from app.core.openapi_tags import ApiTag
from app.schemas.response import SuccessResponse
from app.schemas.seller_verification import SellerVerificationRead, SellerVerificationWrite
from app.schemas.verification_submission import VerificationSubmissionRead
from app.services.seller_verification_service import SellerVerificationService
from app.services.verification_submission_service import VerificationSubmissionService

router = APIRouter(prefix="/me/seller-verification", tags=[ApiTag.SELLER_VERIFICATION])


@router.get("", response_model=SuccessResponse[SellerVerificationRead])
def get_my_seller_verification(
    db: DbSessionDep, current_user: DealCreateDep
) -> SuccessResponse[SellerVerificationRead]:
    return SuccessResponse(
        message=SellerVerificationMessages.RETRIEVED,
        data=SellerVerificationService(db).get_mine(current_user),
    )


@router.put("", response_model=SuccessResponse[SellerVerificationRead])
def save_my_seller_verification(
    payload: SellerVerificationWrite, db: DbSessionDep, current_user: DealCreateDep
) -> SuccessResponse[SellerVerificationRead]:
    return SuccessResponse(
        message=SellerVerificationMessages.SAVED,
        data=SellerVerificationService(db).save_details(payload, current_user),
    )


@router.post(
    "/documents",
    response_model=SuccessResponse[SellerVerificationRead],
    status_code=status.HTTP_201_CREATED,
)
def add_my_seller_document(
    document_key: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
    db: DbSessionDep,
    settings: SettingsDep,
    current_user: DealCreateDep,
) -> SuccessResponse[SellerVerificationRead]:
    return SuccessResponse(
        message=SellerVerificationMessages.DOCUMENT_ADDED,
        data=SellerVerificationService(db).add_document(
            document_key, file, current_user, settings.private_upload_dir
        ),
    )


@router.get("/documents/{document_id}")
def download_my_seller_document(
    document_id: UUID, db: DbSessionDep, current_user: DealCreateDep
) -> FileResponse:
    document = SellerVerificationService(db).get_document(document_id, current_user)
    return FileResponse(
        path=document.storage_path,
        media_type=document.content_type,
        filename=document.file_name,
    )


@router.delete("/documents/{document_id}", response_model=SuccessResponse[SellerVerificationRead])
def delete_my_seller_document(
    document_id: UUID, db: DbSessionDep, current_user: DealCreateDep
) -> SuccessResponse[SellerVerificationRead]:
    return SuccessResponse(
        message=SellerVerificationMessages.DOCUMENT_DELETED,
        data=SellerVerificationService(db).delete_document(document_id, current_user),
    )


@router.post("/submit", response_model=SuccessResponse[SellerVerificationRead])
def submit_my_seller_verification(
    db: DbSessionDep, current_user: DealCreateDep
) -> SuccessResponse[SellerVerificationRead]:
    return SuccessResponse(
        message=SellerVerificationMessages.SUBMITTED,
        data=SellerVerificationService(db).submit(current_user),
    )


@router.post(
    "/submit-all",
    response_model=SuccessResponse[VerificationSubmissionRead],
    description=SUBMISSION_DESCRIPTION,
)
def submit_my_verifications_together(
    submission: VerificationSubmissionDep,
    db: DbSessionDep,
    settings: SettingsDep,
    current_user: DealCreateDep,
) -> SuccessResponse[VerificationSubmissionRead]:
    return SuccessResponse(
        message=SellerVerificationMessages.SUBMITTED,
        data=VerificationSubmissionService(db).submit(
            submission, current_user, settings.private_upload_dir
        ),
    )
