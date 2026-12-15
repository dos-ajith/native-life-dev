from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.deps import DbSessionDep, PaginationDep, require_permission
from app.core.messages import EscalationMessages
from app.core.openapi_tags import ApiTag
from app.core.permissions import PermissionName
from app.models.user import User
from app.plugins.deps import PluginRegistryDep
from app.schemas.escalation import (
    EscalationCandidateRead,
    EscalationClose,
    EscalationListQuery,
    EscalationPick,
    EscalationRead,
    EscalationStage,
)
from app.schemas.pagination import Page
from app.schemas.response import SuccessResponse
from app.services.escalation_queue_service import EscalationQueueService

router = APIRouter(prefix="/admin/escalations", tags=[ApiTag.ADMIN_ESCALATIONS])

EscalationViewerDep = Annotated[User, Depends(require_permission(PermissionName.ESCALATION_VIEW))]
EscalationManagerDep = Annotated[
    User, Depends(require_permission(PermissionName.ESCALATION_MANAGE))
]


def _restarted(escalation: EscalationRead) -> SuccessResponse[EscalationRead]:
    still_waiting = escalation.stage == EscalationStage.WAITING
    return SuccessResponse(
        message=(
            EscalationMessages.STILL_UNANSWERED
            if still_waiting
            else EscalationMessages.SEARCH_RESTARTED
        ),
        data=escalation,
    )


@router.get("", response_model=SuccessResponse[Page[EscalationRead]])
def list_escalations(
    db: DbSessionDep,
    admin: EscalationViewerDep,
    query: Annotated[EscalationListQuery, Depends()],
    pagination: PaginationDep,
) -> SuccessResponse[Page[EscalationRead]]:
    items, total = EscalationQueueService(db).list_page(admin, query, pagination)
    return SuccessResponse(
        message=EscalationMessages.LIST_RETRIEVED, data=Page.create(items, total, pagination)
    )


@router.get("/{escalation_id}", response_model=SuccessResponse[EscalationRead])
def get_escalation(
    escalation_id: UUID, db: DbSessionDep, admin: EscalationViewerDep
) -> SuccessResponse[EscalationRead]:
    return SuccessResponse(
        message=EscalationMessages.RETRIEVED,
        data=EscalationQueueService(db).get(escalation_id, admin),
    )


@router.get(
    "/{escalation_id}/candidates", response_model=SuccessResponse[list[EscalationCandidateRead]]
)
def list_escalation_candidates(
    escalation_id: UUID, db: DbSessionDep, admin: EscalationManagerDep
) -> SuccessResponse[list[EscalationCandidateRead]]:
    return SuccessResponse(
        message=EscalationMessages.CANDIDATES_RETRIEVED,
        data=EscalationQueueService(db).list_candidates(escalation_id, admin),
    )


@router.post("/{escalation_id}/retry", response_model=SuccessResponse[EscalationRead])
def retry_escalation(
    escalation_id: UUID,
    db: DbSessionDep,
    registry: PluginRegistryDep,
    admin: EscalationManagerDep,
) -> SuccessResponse[EscalationRead]:
    return _restarted(EscalationQueueService(db, registry).retry(escalation_id, admin))


@router.post("/{escalation_id}/pick", response_model=SuccessResponse[EscalationRead])
def pick_escalation_candidate(
    escalation_id: UUID,
    payload: EscalationPick,
    db: DbSessionDep,
    registry: PluginRegistryDep,
    admin: EscalationManagerDep,
) -> SuccessResponse[EscalationRead]:
    service = EscalationQueueService(db, registry)
    return _restarted(service.pick(escalation_id, payload.candidate_id, admin))


@router.post("/{escalation_id}/close", response_model=SuccessResponse[EscalationRead])
def close_escalation(
    escalation_id: UUID, payload: EscalationClose, db: DbSessionDep, admin: EscalationManagerDep
) -> SuccessResponse[EscalationRead]:
    return SuccessResponse(
        message=EscalationMessages.CLOSED,
        data=EscalationQueueService(db).close(escalation_id, payload.note, admin),
    )
