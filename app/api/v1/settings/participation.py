from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep, require_permission
from app.core.messages import SettingMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.participation_settings import ParticipationSettingsRead
from app.schemas.response import SuccessResponse
from app.services.participation_settings_service import ParticipationSettingsService

router = APIRouter(prefix="/admin/participation-settings", tags=[ApiTag.ADMIN_SETTINGS])

ParticipationSettingsViewDep = Annotated[
    User, Depends(require_permission(PermissionName.PARTICIPATION_SETTINGS_VIEW))
]


@router.get("", response_model=SuccessResponse[ParticipationSettingsRead])
def participation_settings(
    db: DbSessionDep, _: ParticipationSettingsViewDep
) -> SuccessResponse[ParticipationSettingsRead]:
    current = ParticipationSettingsService(db).current()
    return SuccessResponse(
        message=SettingMessages.PARTICIPATION_RETRIEVED,
        data=ParticipationSettingsRead.model_validate(current),
    )
