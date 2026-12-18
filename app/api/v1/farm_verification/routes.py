from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Form, UploadFile, status
from fastapi.responses import FileResponse

from app.api.deps import DbSessionDep, SettingsDep
from app.api.v1.deals.permissions import DealCreateDep
from app.core.messages import FarmVerificationMessages
from app.core.openapi_tags import ApiTag
from app.schemas.farm_verification import FarmVerificationRead, FarmVerificationWrite
from app.schemas.response import SuccessResponse
from app.services.farm_verification_service import FarmVerificationService

router = APIRouter(prefix="/me/farm-verification", tags=[ApiTag.FARM_VERIFICATION])


@router.get("", response_model=SuccessResponse[FarmVerificationRead])
def get_my_farm_verification(
    db: DbSessionDep, current_user: DealCreateDep
) -> SuccessResponse[FarmVerificationRead]:
    return SuccessResponse(
        message=FarmVerificationMessages.RETRIEVED,
        data=FarmVerificationService(db).get_mine(current_user),
    )


@router.put("", response_model=SuccessResponse[FarmVerificationRead])
def save_my_farm_location(
    payload: FarmVerificationWrite, db: DbSessionDep, current_user: DealCreateDep
) -> SuccessResponse[FarmVerificationRead]:
    return SuccessResponse(
        message=FarmVerificationMessages.SAVED,
        data=FarmVerificationService(db).save_location(payload, current_user),
    )


@router.post(
    "/files",
    response_model=SuccessResponse[FarmVerificationRead],
    status_code=status.HTTP_201_CREATED,
)
def add_my_farm_file(
    document_key: Annotated[str, Form()],
    file: Annotated[UploadFile, File()],
    db: DbSessionDep,
    settings: SettingsDep,
    current_user: DealCreateDep,
) -> SuccessResponse[FarmVerificationRead]:
    return SuccessResponse(
        message=FarmVerificationMessages.FILE_ADDED,
        data=FarmVerificationService(db).add_file(
            document_key, file, current_user, settings.private_upload_dir
        ),
    )


@router.get("/files/{file_id}")
def download_my_farm_file(
    file_id: UUID, db: DbSessionDep, current_user: DealCreateDep
) -> FileResponse:
    file = FarmVerificationService(db).get_file(file_id, current_user)
    return FileResponse(
        path=file.storage_path, media_type=file.content_type, filename=file.file_name
    )


@router.delete("/files/{file_id}", response_model=SuccessResponse[FarmVerificationRead])
def delete_my_farm_file(
    file_id: UUID, db: DbSessionDep, current_user: DealCreateDep
) -> SuccessResponse[FarmVerificationRead]:
    return SuccessResponse(
        message=FarmVerificationMessages.FILE_DELETED,
        data=FarmVerificationService(db).delete_file(file_id, current_user),
    )


@router.post("/submit", response_model=SuccessResponse[FarmVerificationRead])
def submit_my_farm_verification(
    db: DbSessionDep, current_user: DealCreateDep
) -> SuccessResponse[FarmVerificationRead]:
    return SuccessResponse(
        message=FarmVerificationMessages.SUBMITTED,
        data=FarmVerificationService(db).submit(current_user),
    )
