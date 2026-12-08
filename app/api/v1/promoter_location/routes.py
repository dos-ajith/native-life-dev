from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import CurrentActiveUserDep, DbSessionDep
from app.core.exceptions import AuthorizationError
from app.core.messages import PromoterLocationMessages
from app.core.openapi_tags import ApiTag
from app.models.user import User
from app.schemas.promoter_location import PromoterLocationRead, PromoterLocationSave
from app.schemas.response import SuccessResponse
from app.services.promoter_location_service import PromoterLocationService
from app.services.promoter_team_scope import is_verified_promoter

router = APIRouter(prefix="/me/promoter-location", tags=[ApiTag.PROMOTER_LOCATION])


def require_verified_promoter(user: CurrentActiveUserDep) -> User:
    if not is_verified_promoter(user):
        raise AuthorizationError(PromoterLocationMessages.PROMOTER_ONLY)
    return user


VerifiedPromoterDep = Annotated[User, Depends(require_verified_promoter)]


@router.get("", response_model=SuccessResponse[PromoterLocationRead | None])
def get_my_promoter_location(
    db: DbSessionDep, current_user: VerifiedPromoterDep
) -> SuccessResponse[PromoterLocationRead | None]:
    location = PromoterLocationService(db).get_mine(current_user)
    return SuccessResponse(
        message=PromoterLocationMessages.RETRIEVED,
        data=PromoterLocationRead.from_location(location) if location else None,
    )


@router.put("", response_model=SuccessResponse[PromoterLocationRead])
def save_my_promoter_location(
    payload: PromoterLocationSave, db: DbSessionDep, current_user: VerifiedPromoterDep
) -> SuccessResponse[PromoterLocationRead]:
    location = PromoterLocationService(db).save(payload, current_user)
    return SuccessResponse(
        message=PromoterLocationMessages.SAVED,
        data=PromoterLocationRead.from_location(location),
    )
