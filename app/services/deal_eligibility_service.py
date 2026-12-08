from uuid import UUID

from sqlalchemy.orm import Session

from app.core.permissions import RoleSlug
from app.models.user import User
from app.repositories.role_repository import RoleRepository
from app.repositories.user_role_assignment_repository import UserRoleAssignmentRepository


class DealEligibilityService:
    def __init__(self, db: Session) -> None:
        self._roles = RoleRepository(db)
        self._assignments = UserRoleAssignmentRepository(db)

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
