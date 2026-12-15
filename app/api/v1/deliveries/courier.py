import mimetypes
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import FileResponse

from app.api.deps import DbSessionDep, PaginationDep, SettingsDep
from app.api.v1.deliveries.permissions import DeliveryPartnerDep
from app.core.messages import (
    DeliveryRequestMessages,
    DeliveryRouteRunMessages,
    DeliveryTeamMessages,
)
from app.core.openapi_tags import ApiTag
from app.models.delivery_attempt import ATTEMPT_NOTE_LENGTH, DeliveryFailureReason
from app.plugins.deps import PluginRegistryDep
from app.schemas.courier import (
    CourierOfferRead,
    CourierProfileRead,
    CourierRequestListQuery,
    CourierRequestRead,
    CourierRouteRead,
    CourierRunOfferRead,
    CourierSummaryQuery,
    CourierSummaryRead,
    RouteRunRead,
)
from app.schemas.delivery_cash import (
    CashCollectedQuery,
    CashCollectedRead,
    CashHandoverDateQuery,
    CashHandoverRead,
    CashInHandRead,
)
from app.schemas.delivery_request import DeliveryStopRead, DeliveryStopsQuery
from app.schemas.pagination import Page
from app.schemas.partner_statement import PartnerStatementRead
from app.schemas.response import SuccessResponse
from app.services.courier_request_service import CourierRequestService
from app.services.courier_service import CourierService
from app.services.courier_summary_service import CourierSummaryService
from app.services.delivery_cash_handover_service import DeliveryCashHandoverService
from app.services.delivery_cash_service import DeliveryCashService
from app.services.delivery_failure_service import DeliveryFailureService, FailedAttempt
from app.services.delivery_handover_service import DeliveryHandoverService
from app.services.delivery_proof_service import DeliveryProofService
from app.services.delivery_route_run_service import DeliveryRouteRunService
from app.services.handover_otp import HANDOVER_OTP_LENGTH
from app.services.instant_job_service import InstantJobService
from app.services.instant_pickup_service import InstantPickupService
from app.services.partner_statement_service import PartnerStatementService
from app.services.route_run_offer_service import RouteRunOfferService
from app.services.route_stops_service import RouteStopsService

OTP_PATTERN = rf"^[0-9]{{{HANDOVER_OTP_LENGTH}}}$"

router = APIRouter(prefix="/me/courier", tags=[ApiTag.DELIVERY_COURIER])


@router.get("/profile", response_model=SuccessResponse[CourierProfileRead])
def get_my_courier_profile(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CourierProfileRead]:
    return SuccessResponse(
        message=DeliveryTeamMessages.PROFILE_RETRIEVED,
        data=CourierService(db).profile(current_user),
    )


@router.get("/summary", response_model=SuccessResponse[CourierSummaryRead])
def get_my_delivery_summary(
    db: DbSessionDep,
    current_user: DeliveryPartnerDep,
    query: Annotated[CourierSummaryQuery, Query()],
) -> SuccessResponse[CourierSummaryRead]:
    return SuccessResponse(
        message=DeliveryTeamMessages.SUMMARY_RETRIEVED,
        data=CourierSummaryService(db).summary(current_user, query.period()),
    )


@router.get("/routes", response_model=SuccessResponse[list[CourierRouteRead]])
def list_my_assigned_routes(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[list[CourierRouteRead]]:
    return SuccessResponse(
        message=DeliveryTeamMessages.ROUTES_RETRIEVED,
        data=CourierService(db).list_routes(current_user),
    )


@router.get("/routes/{route_id}", response_model=SuccessResponse[CourierRouteRead])
def get_my_assigned_route(
    route_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CourierRouteRead]:
    return SuccessResponse(
        message=DeliveryTeamMessages.ROUTE_RETRIEVED,
        data=CourierService(db).get_route(route_id, current_user),
    )


@router.get("/routes/{route_id}/stops", response_model=SuccessResponse[list[DeliveryStopRead]])
def list_my_route_stops(
    route_id: UUID,
    db: DbSessionDep,
    current_user: DeliveryPartnerDep,
    query: Annotated[DeliveryStopsQuery, Query()],
) -> SuccessResponse[list[DeliveryStopRead]]:
    stops = RouteStopsService(db).for_courier(route_id, query.delivery_date, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.STOPS_RETRIEVED, data=stops)


@router.post("/routes/{route_id}/start", response_model=SuccessResponse[CourierRouteRead])
def start_my_route(
    route_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CourierRouteRead]:
    DeliveryRouteRunService(db).start(route_id, current_user)
    return SuccessResponse(
        message=DeliveryRouteRunMessages.STARTED,
        data=CourierService(db).get_route(route_id, current_user),
    )


@router.post("/routes/{route_id}/finish", response_model=SuccessResponse[CourierRouteRead])
def finish_my_route(
    route_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CourierRouteRead]:
    DeliveryRouteRunService(db).finish(route_id, current_user)
    return SuccessResponse(
        message=DeliveryRouteRunMessages.FINISHED,
        data=CourierService(db).finished_route(route_id),
    )


@router.get("/requests", response_model=SuccessResponse[list[CourierRequestRead]])
def list_my_assigned_requests(
    db: DbSessionDep,
    current_user: DeliveryPartnerDep,
    query: Annotated[CourierRequestListQuery, Query()],
) -> SuccessResponse[list[CourierRequestRead]]:
    requests = CourierRequestService(db).list_for(current_user, query.status, query.period())
    return SuccessResponse(message=DeliveryTeamMessages.REQUESTS_RETRIEVED, data=requests)


@router.get("/requests/{request_id}", response_model=SuccessResponse[CourierRequestRead])
def get_my_assigned_request(
    request_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CourierRequestRead]:
    request = CourierRequestService(db).get_for(request_id, current_user)
    return SuccessResponse(message=DeliveryTeamMessages.REQUEST_RETRIEVED, data=request)


@router.post("/requests/{request_id}/start", response_model=SuccessResponse[CourierRequestRead])
def start_my_delivery(
    request_id: UUID,
    db: DbSessionDep,
    settings: SettingsDep,
    current_user: DeliveryPartnerDep,
) -> SuccessResponse[CourierRequestRead]:
    DeliveryHandoverService(db, settings.private_upload_dir).start(request_id, current_user)
    request = CourierRequestService(db).get_for(request_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.STARTED, data=request)


@router.post("/requests/{request_id}/complete", response_model=SuccessResponse[CourierRequestRead])
def complete_my_delivery(
    request_id: UUID,
    db: DbSessionDep,
    settings: SettingsDep,
    current_user: DeliveryPartnerDep,
    otp: Annotated[str, Form(pattern=OTP_PATTERN)],
    proof_image: Annotated[UploadFile, File()],
    cash_collected: Annotated[bool, Form()] = False,
) -> SuccessResponse[CourierRequestRead]:
    DeliveryHandoverService(db, settings.private_upload_dir).complete(
        request_id, otp, proof_image, cash_collected, current_user
    )
    request = CourierRequestService(db).get_for(request_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.COMPLETED, data=request)


@router.post("/requests/{request_id}/fail", response_model=SuccessResponse[CourierRequestRead])
def fail_my_delivery(
    request_id: UUID,
    db: DbSessionDep,
    settings: SettingsDep,
    registry: PluginRegistryDep,
    current_user: DeliveryPartnerDep,
    reason: Annotated[DeliveryFailureReason, Form()],
    note: Annotated[str | None, Form(max_length=ATTEMPT_NOTE_LENGTH)] = None,
    photo: Annotated[UploadFile | None, File()] = None,
) -> SuccessResponse[CourierRequestRead]:
    final = DeliveryFailureService(db, settings.private_upload_dir, registry).fail(
        request_id,
        FailedAttempt(reason=reason, note=note.strip() if note else None, photo=photo),
        current_user,
    )
    request = CourierRequestService(db).get_for(request_id, current_user)
    if request.return_pending:
        message = DeliveryRequestMessages.FAILED_RETURN_PARCEL
    elif final:
        message = DeliveryRequestMessages.FAILED
    else:
        message = DeliveryRequestMessages.ATTEMPT_RECORDED
    return SuccessResponse(message=message, data=request)


@router.get("/offers", response_model=SuccessResponse[list[CourierOfferRead]])
def list_my_delivery_offers(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[list[CourierOfferRead]]:
    return SuccessResponse(
        message=DeliveryRequestMessages.OFFERS_RETRIEVED,
        data=InstantJobService(db).list_offers(current_user),
    )


@router.post("/offers/{request_id}/accept", response_model=SuccessResponse[CourierRequestRead])
def accept_my_delivery_offer(
    request_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CourierRequestRead]:
    InstantJobService(db).accept(request_id, current_user)
    request = CourierRequestService(db).get_for(request_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.OFFER_ACCEPTED, data=request)


@router.post("/offers/{request_id}/reject", response_model=SuccessResponse[None])
def reject_my_delivery_offer(
    request_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[None]:
    InstantJobService(db).reject(request_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.OFFER_REJECTED, data=None)


@router.post("/requests/{request_id}/cancel", response_model=SuccessResponse[CourierRequestRead])
def cancel_my_delivery(
    request_id: UUID,
    db: DbSessionDep,
    registry: PluginRegistryDep,
    current_user: DeliveryPartnerDep,
) -> SuccessResponse[CourierRequestRead]:
    InstantJobService(db, registry).cancel(request_id, current_user)
    request = CourierRequestService(db).get_for(request_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.PARTNER_CANCELLED, data=request)


@router.post(
    "/requests/{request_id}/pickup-code/renew",
    response_model=SuccessResponse[CourierRequestRead],
)
def renew_my_pickup_code(
    request_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CourierRequestRead]:
    InstantPickupService(db).renew(request_id, current_user)
    request = CourierRequestService(db).get_for(request_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.PICKUP_CODE_RENEWED, data=request)


@router.post(
    "/requests/{request_id}/return",
    response_model=SuccessResponse[CourierRequestRead],
)
def return_my_parcel(
    request_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CourierRequestRead]:
    InstantPickupService(db).mark_returned(request_id, current_user)
    request = CourierRequestService(db).get_for(request_id, current_user)
    return SuccessResponse(message=DeliveryRequestMessages.PARCEL_RETURNED, data=request)


@router.get("/cash", response_model=SuccessResponse[CashCollectedRead])
def get_my_cash_collected(
    db: DbSessionDep,
    current_user: DeliveryPartnerDep,
    query: Annotated[CashCollectedQuery, Query()],
) -> SuccessResponse[CashCollectedRead]:
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_RETRIEVED,
        data=DeliveryCashService(db).for_courier(current_user, query.period()),
    )


@router.get("/cash/in-hand", response_model=SuccessResponse[CashInHandRead])
def get_my_cash_in_hand(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[CashInHandRead]:
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_IN_HAND_RETRIEVED,
        data=DeliveryCashService(db).in_hand_of_courier(current_user),
    )


@router.get("/statement", response_model=SuccessResponse[PartnerStatementRead])
def get_my_statement(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[PartnerStatementRead]:
    return SuccessResponse(
        message=DeliveryTeamMessages.STATEMENT_RETRIEVED,
        data=PartnerStatementService(db).statement(current_user),
    )


@router.get("/cash/handovers", response_model=SuccessResponse[Page[CashHandoverRead]])
def list_my_cash_handovers(
    db: DbSessionDep,
    current_user: DeliveryPartnerDep,
    params: PaginationDep,
    query: Annotated[CashHandoverDateQuery, Query()],
) -> SuccessResponse[Page[CashHandoverRead]]:
    items, total = DeliveryCashHandoverService(db).list_for_courier(
        current_user, query.period(), params
    )
    return SuccessResponse(
        message=DeliveryRequestMessages.CASH_HANDOVERS_RETRIEVED,
        data=Page[CashHandoverRead].create(items=items, total=total, params=params),
    )


@router.get("/requests/{request_id}/proof")
def get_my_delivery_proof(
    request_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> FileResponse:
    path = DeliveryProofService(db).path_for_courier(request_id, current_user)
    return FileResponse(path, media_type=mimetypes.guess_type(path)[0])


@router.get("/requests/{request_id}/attempts/{attempt_id}/photo")
def get_my_attempt_photo(
    request_id: UUID, attempt_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> FileResponse:
    path = DeliveryProofService(db).attempt_photo_for_courier(request_id, attempt_id, current_user)
    return FileResponse(path, media_type=mimetypes.guess_type(path)[0])


@router.get("/run-offers", response_model=SuccessResponse[list[CourierRunOfferRead]])
def list_my_run_offers(
    db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[list[CourierRunOfferRead]]:
    return SuccessResponse(
        message=DeliveryRouteRunMessages.OFFERS_RETRIEVED,
        data=RouteRunOfferService(db).list_offers(current_user),
    )


@router.post("/run-offers/{run_id}/accept", response_model=SuccessResponse[RouteRunRead])
def accept_my_run_offer(
    run_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[RouteRunRead]:
    run = RouteRunOfferService(db).accept(run_id, current_user)
    return SuccessResponse(
        message=DeliveryRouteRunMessages.OFFER_ACCEPTED, data=RouteRunRead.of(run)
    )


@router.post("/run-offers/{run_id}/reject", response_model=SuccessResponse[None])
def reject_my_run_offer(
    run_id: UUID, db: DbSessionDep, current_user: DeliveryPartnerDep
) -> SuccessResponse[None]:
    RouteRunOfferService(db).reject(run_id, current_user)
    return SuccessResponse(message=DeliveryRouteRunMessages.OFFER_REJECTED, data=None)
