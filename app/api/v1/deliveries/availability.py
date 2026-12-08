from fastapi import APIRouter

from app.api.deps import DbSessionDep
from app.api.v1.deliveries.permissions import DeliveryPartnerDep
from app.core.messages import PartnerAvailabilityMessages
from app.core.openapi_tags import ApiTag
from app.schemas.delivery_route import LocationUpdate
from app.schemas.partner_availability import GoOnline, PartnerAvailabilityRead
from app.schemas.response import SuccessResponse
from app.services.partner_availability_service import PartnerAvailabilityService

router = APIRouter(prefix="/me/courier/availability", tags=[ApiTag.DELIVERY_COURIER])


@router.get("", response_model=SuccessResponse[PartnerAvailabilityRead])
def get_my_availability(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[PartnerAvailabilityRead]:
    return SuccessResponse(
        message=PartnerAvailabilityMessages.RETRIEVED,
        data=PartnerAvailabilityService(db).status(current_user),
    )


@router.put("", response_model=SuccessResponse[PartnerAvailabilityRead])
def go_online(
    payload: GoOnline, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[PartnerAvailabilityRead]:
    return SuccessResponse(
        message=PartnerAvailabilityMessages.WENT_ONLINE,
        data=PartnerAvailabilityService(db).go_online(payload, current_user),
    )


@router.delete("", response_model=SuccessResponse[PartnerAvailabilityRead])
def go_offline(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[PartnerAvailabilityRead]:
    return SuccessResponse(
        message=PartnerAvailabilityMessages.WENT_OFFLINE,
        data=PartnerAvailabilityService(db).go_offline(current_user),
    )


@router.put("/location", response_model=SuccessResponse[None])
def report_my_location(
    payload: LocationUpdate, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[None]:
    PartnerAvailabilityService(db).report_location(payload, current_user)
    return SuccessResponse(message=PartnerAvailabilityMessages.LOCATION_UPDATED, data=None)
