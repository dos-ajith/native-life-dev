from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep, require_permission
from app.core.messages import SettingMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.delivery_partner_settings import DeliveryPartnerSettingsRead
from app.schemas.response import SuccessResponse
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService

router = APIRouter(prefix="/admin/delivery-partner-settings", tags=[ApiTag.ADMIN_SETTINGS])

DeliveryPartnerSettingsViewDep = Annotated[
    User, Depends(require_permission(PermissionName.DELIVERY_PARTNER_SETTINGS_VIEW))
]


@router.get("", response_model=SuccessResponse[DeliveryPartnerSettingsRead])
def delivery_partner_settings(
    db: DbSessionDep, _: DeliveryPartnerSettingsViewDep
) -> SuccessResponse[DeliveryPartnerSettingsRead]:
    current = DeliveryPartnerSettingsService(db).current()
    return SuccessResponse(
        message=SettingMessages.DELIVERY_PARTNER_RETRIEVED,
        data=DeliveryPartnerSettingsRead.model_validate(current),
    )
