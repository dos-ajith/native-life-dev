from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep, PaginationDep, require_permission
from app.core.messages import RatingReportMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.schemas.pagination import Page
from app.schemas.rating_report import (
    RatingReportDismiss,
    RatingReportListQuery,
    RatingReportRead,
    RatingReportUphold,
)
from app.schemas.response import SuccessResponse
from app.services.rating_moderation_service import RatingModerationService

router = APIRouter(prefix="/admin/rating-reports", tags=[ApiTag.ADMIN_RATING_REPORTS])

ReportViewerDep = Annotated[User, Depends(require_permission(PermissionName.RATING_REPORT_VIEW))]
ReportManagerDep = Annotated[
    User, Depends(require_permission(PermissionName.RATING_REPORT_MANAGE))
]


@router.get("", response_model=SuccessResponse[Page[RatingReportRead]])
def list_rating_reports(
    db: DbSessionDep,
    admin: ReportViewerDep,
    query: Annotated[RatingReportListQuery, Depends()],
    pagination: PaginationDep,
) -> SuccessResponse[Page[RatingReportRead]]:
    items, total = RatingModerationService(db).list_page(admin, query, pagination)
    return SuccessResponse(
        message=RatingReportMessages.LIST_RETRIEVED, data=Page.create(items, total, pagination)
    )


@router.get("/{report_id}", response_model=SuccessResponse[RatingReportRead])
def get_rating_report(
    report_id: UUID, db: DbSessionDep, admin: ReportViewerDep
) -> SuccessResponse[RatingReportRead]:
    return SuccessResponse(
        message=RatingReportMessages.RETRIEVED,
        data=RatingModerationService(db).get(report_id, admin),
    )


@router.post("/{report_id}/uphold", response_model=SuccessResponse[RatingReportRead])
def uphold_rating_report(
    report_id: UUID, payload: RatingReportUphold, db: DbSessionDep, admin: ReportManagerDep
) -> SuccessResponse[RatingReportRead]:
    return SuccessResponse(
        message=RatingReportMessages.UPHELD,
        data=RatingModerationService(db).uphold(report_id, payload, admin),
    )


@router.post("/{report_id}/dismiss", response_model=SuccessResponse[RatingReportRead])
def dismiss_rating_report(
    report_id: UUID, payload: RatingReportDismiss, db: DbSessionDep, admin: ReportManagerDep
) -> SuccessResponse[RatingReportRead]:
    return SuccessResponse(
        message=RatingReportMessages.DISMISSED,
        data=RatingModerationService(db).dismiss(report_id, payload, admin),
    )
