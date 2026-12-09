from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.messages import RoleManagementMessages
from app.core.permissions import RoleSlug
from app.models.user import User
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.repositories.role_open_work_repository import RoleOpenWorkRepository


class RoleDowngradeGuard:
    def __init__(self, db: Session) -> None:
        self._work = RoleOpenWorkRepository(db)
        self._availability = PartnerAvailabilityRepository(db)

    def ensure_clear(self, user: User, role_slug: str) -> None:
        if role_slug == RoleSlug.DELIVERY_PARTNER:
            self._require(
                not self._availability.is_on_a_job(user.id), RoleManagementMessages.OPEN_PARTNER_JOB
            )
        elif role_slug == RoleSlug.PROMOTER:
            self._require(
                not self._work.has_open_route_orders(user.id),
                RoleManagementMessages.OPEN_ROUTE_ORDERS,
            )
            self._require(
                not self._work.has_deal_in_review(user.id), RoleManagementMessages.DEAL_IN_REVIEW
            )
        elif role_slug == RoleSlug.BUSINESS_SERVICE_PROVIDER:
            self._require(
                not self._work.has_active_business_orders(user.id),
                RoleManagementMessages.ACTIVE_BUSINESS_ORDERS,
            )

    @staticmethod
    def _require(clear: bool, message: str) -> None:
        if not clear:
            raise BusinessRuleError(message)
