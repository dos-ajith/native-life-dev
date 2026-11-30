from uuid import UUID

from fastapi import APIRouter

from app.api.deps import DbSessionDep
from app.api.v1.deliveries.permissions import DeliveryTeamMemberDep
from app.core.messages import DeliveryRequestMessages
from app.core.openapi_tags import ApiTag
from app.schemas.delivery_route import LocationUpdate
from app.schemas.response import SuccessResponse
from app.services.delivery_tracking_service import DeliveryTrackingService, LocationReport

router = APIRouter(tags=[ApiTag.DELIVERY_TRACKING])


@router.put("/me/delivery-routes/{route_id}/location", response_model=SuccessResponse[None])
def update_route_location(
    route_id: UUID, payload: LocationUpdate, db: DbSessionDep, current_user: DeliveryTeamMemberDep
) -> SuccessResponse[None]:
    DeliveryTrackingService(db).record(
        LocationReport(
            route_id=route_id,
            latitude=payload.latitude,
            longitude=payload.longitude,
            accuracy_m=payload.accuracy_m,
            recorded_at=payload.recorded_at,
        ),
        current_user.id,
    )
    return SuccessResponse(message=DeliveryRequestMessages.LOCATION_UPDATED, data=None)
