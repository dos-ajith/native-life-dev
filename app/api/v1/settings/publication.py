from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep, require_permission
from app.core.messages import SettingMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.publication_settings import PublicationSettingsRead
from app.schemas.response import SuccessResponse
from app.services.publication_settings_service import PublicationSettingsService

router = APIRouter(prefix="/admin/publication-settings", tags=[ApiTag.ADMIN_SETTINGS])

PublicationSettingsViewDep = Annotated[
    User, Depends(require_permission(PermissionName.PUBLICATION_SETTINGS_VIEW))
]


@router.get("", response_model=SuccessResponse[PublicationSettingsRead])
def publication_settings(
    db: DbSessionDep, _: PublicationSettingsViewDep
) -> SuccessResponse[PublicationSettingsRead]:
    current = PublicationSettingsService(db).current()
    return SuccessResponse(
        message=SettingMessages.PUBLICATION_RETRIEVED,
        data=PublicationSettingsRead.model_validate(current),
    )
