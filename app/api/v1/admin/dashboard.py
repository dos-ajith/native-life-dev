from typing import Annotated

from fastapi import APIRouter, Query

from app.api.deps import DbSessionDep, SettingsDep
from app.api.v1.admin.permissions import DashboardAccessDep, OperationsDashboardDep
from app.core.messages import DashboardMessages
from app.core.openapi_tags import ApiTag
from app.schemas.dashboard import DashboardQuery, DashboardSummaryRead
from app.schemas.operations_dashboard import OperationsDashboardRead
from app.schemas.response import SuccessResponse
from app.services.dashboard_service import DashboardService
from app.services.operations_dashboard_service import OperationsDashboardService

router = APIRouter(prefix="/admin/dashboard")


@router.get(
    "/summary",
    response_model=SuccessResponse[DashboardSummaryRead],
    tags=[ApiTag.ADMIN_DASHBOARD],
)
def dashboard_summary(
    db: DbSessionDep,
    settings: SettingsDep,
    access: DashboardAccessDep,
    query: Annotated[DashboardQuery, Query()],
) -> SuccessResponse[DashboardSummaryRead]:
    summary = DashboardService(db).summary(query, settings.default_currency, access)
    return SuccessResponse(message=DashboardMessages.SUMMARY_RETRIEVED, data=summary)


@router.get(
    "/operations",
    response_model=SuccessResponse[OperationsDashboardRead],
    tags=[ApiTag.ADMIN_DASHBOARD_OPERATIONS],
)
def dashboard_operations(
    db: DbSessionDep, settings: SettingsDep, _: OperationsDashboardDep
) -> SuccessResponse[OperationsDashboardRead]:
    operations = OperationsDashboardService(db).current(settings.default_currency)
    return SuccessResponse(message=DashboardMessages.OPERATIONS_RETRIEVED, data=operations)
