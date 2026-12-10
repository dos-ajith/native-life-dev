from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.role_document_requirement import RoleDocumentRequirement


class RoleDocumentRequirementRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, requirement_id: UUID) -> RoleDocumentRequirement | None:
        return self._db.get(RoleDocumentRequirement, requirement_id)

    def list_for_role(self, role_id: UUID) -> list[RoleDocumentRequirement]:
        return self.list_for_roles([role_id])

    def list_for_roles(self, role_ids: Sequence[UUID]) -> list[RoleDocumentRequirement]:
        if not role_ids:
            return []
        return list(
            self._db.scalars(
                select(RoleDocumentRequirement)
                .where(RoleDocumentRequirement.role_id.in_(role_ids))
                .order_by(RoleDocumentRequirement.sort_order, RoleDocumentRequirement.key)
            )
        )

    def key_exists(self, role_id: UUID, key: str) -> bool:
        return (
            self._db.scalar(
                select(RoleDocumentRequirement.id).where(
                    RoleDocumentRequirement.role_id == role_id,
                    RoleDocumentRequirement.key == key,
                )
            )
            is not None
        )

    def add(self, requirement: RoleDocumentRequirement) -> RoleDocumentRequirement:
        self._db.add(requirement)
        self._db.commit()
        self._db.refresh(requirement)
        return requirement

    def save(self, requirement: RoleDocumentRequirement) -> RoleDocumentRequirement:
        self._db.commit()
        self._db.refresh(requirement)
        return requirement

    def delete(self, requirement: RoleDocumentRequirement) -> None:
        self._db.delete(requirement)
        self._db.commit()
