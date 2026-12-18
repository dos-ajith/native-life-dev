from typing import Annotated

from fastapi import Depends

from app.api.deps import (
    CurrentActiveUserDep,
    DbSessionDep,
    require_any_permission,
    require_permission,
)
from app.core.exceptions import AuthorizationError
from app.core.messages import DealMessages, DeliveryMessages
from app.core.permissions import PermissionName
from app.models.user import User
from app.services.deal_eligibility_service import DealEligibilityService
from app.services.delivery_access_service import DeliveryAccessService

DealCreateDep = Annotated[User, Depends(require_permission(PermissionName.DEAL_CREATE))]
DealAdminViewDep = Annotated[
    User,
    Depends(
        require_any_permission(
            PermissionName.DEAL_VIEW_ANY,
            PermissionName.DEAL_UNPUBLISH_ANY,
            PermissionName.DEAL_REVIEW_HELD,
        )
    ),
]
HeldDealReviewerDep = Annotated[User, Depends(require_permission(PermissionName.DEAL_REVIEW_HELD))]
DealUnpublishDep = Annotated[
    User,
    Depends(require_any_permission(PermissionName.DEAL_CREATE, PermissionName.DEAL_UNPUBLISH_ANY)),
]


def require_deal_acceptor(user: CurrentActiveUserDep, db: DbSessionDep) -> User:
    if not DealEligibilityService(db).is_verified_promoter(user):
        raise AuthorizationError(DealMessages.NOT_ACCEPTOR)
    return user


DealAcceptorDep = Annotated[User, Depends(require_deal_acceptor)]


def require_delivery_settings_role(user: CurrentActiveUserDep, db: DbSessionDep) -> User:
    if not DeliveryAccessService(db).holds_role(user):
        raise AuthorizationError(DeliveryMessages.NOT_ALLOWED)
    return user


DeliverySettingsManagerDep = Annotated[User, Depends(require_delivery_settings_role)]
