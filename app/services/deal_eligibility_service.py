from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import AuthorizationError, BusinessRuleError
from app.core.messages import DealMessages
from app.core.permissions import RoleSlug
from app.models.business import Business, BusinessVerificationStatus
from app.models.deal import DealType
from app.models.seller_verification import SellerVerificationStatus
from app.models.user import User
from app.repositories.farm_verification_repository import FarmVerificationRepository
from app.repositories.payout_repository import PayoutAccountRepository
from app.repositories.role_repository import RoleRepository
from app.repositories.seller_verification_repository import SellerVerificationRepository
from app.repositories.user_role_assignment_repository import UserRoleAssignmentRepository


class DealEligibilityService:
    def __init__(self, db: Session) -> None:
        self._roles = RoleRepository(db)
        self._assignments = UserRoleAssignmentRepository(db)
        self._verifications = SellerVerificationRepository(db)
        self._farms = FarmVerificationRepository(db)
        self._payout_accounts = PayoutAccountRepository(db)

    def ensure_can_sell(self, seller: User, business: Business | None) -> None:
        if business is None:
            self._ensure_individual_can_sell(seller)
        else:
            self._ensure_business_can_sell(business)

    def ensure_can_pre_book(self, seller: User, deal_type: DealType) -> None:
        if deal_type != DealType.BULK_DEAL:
            raise BusinessRuleError(DealMessages.PRE_BOOKING_BULK_ONLY)
        farm = self._farms.get_by_user(seller.id)
        if farm is None or farm.status != SellerVerificationStatus.APPROVED:
            raise AuthorizationError(DealMessages.FARM_NOT_VERIFIED)

    def _ensure_individual_can_sell(self, seller: User) -> None:
        if not (self.is_verified_promoter(seller) or self._is_approved_seller(seller)):
            raise AuthorizationError(DealMessages.SELLER_NOT_VERIFIED)
        if self._payout_accounts.personal(seller.id) is None:
            raise BusinessRuleError(DealMessages.PAYOUT_ACCOUNT_REQUIRED)

    def _ensure_business_can_sell(self, business: Business) -> None:
        if business.verification_status != BusinessVerificationStatus.VERIFIED:
            raise BusinessRuleError(DealMessages.BUSINESS_NOT_VERIFIED)
        if self._payout_accounts.for_business(business.id) is None:
            raise BusinessRuleError(DealMessages.BUSINESS_PAYOUT_ACCOUNT_REQUIRED)

    def _is_approved_seller(self, seller: User) -> bool:
        verification = self._verifications.get_by_user(seller.id)
        return verification is not None and verification.status == SellerVerificationStatus.APPROVED

    def is_verified_promoter(self, user: User) -> bool:
        return self.verified_promoter_role_id(user) is not None

    def verified_promoter_role_id(self, user: User) -> UUID | None:
        promoter = self._roles.get_by_slug(RoleSlug.PROMOTER)
        if promoter is None:
            return None
        return next(
            (
                assignment.role_id
                for assignment in self._assignments.list_for_users([user.id])
                if assignment.role_id == promoter.id and assignment.verified_at is not None
            ),
            None,
        )
