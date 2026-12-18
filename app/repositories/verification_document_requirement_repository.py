from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.verification_document_requirement import (
    VerificationDocumentRequirement,
    VerificationPurpose,
)


class VerificationDocumentRequirementRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_id(self, requirement_id: UUID) -> VerificationDocumentRequirement | None:
        return self._db.get(VerificationDocumentRequirement, requirement_id)

    def list_for(self, purpose: VerificationPurpose) -> list[VerificationDocumentRequirement]:
        return list(
            self._db.scalars(
                select(VerificationDocumentRequirement)
                .where(VerificationDocumentRequirement.purpose == purpose)
                .order_by(
                    VerificationDocumentRequirement.sort_order,
                    VerificationDocumentRequirement.key,
                )
            )
        )

    def get_by_key(
        self, purpose: VerificationPurpose, key: str
    ) -> VerificationDocumentRequirement | None:
        return self._db.scalar(
            select(VerificationDocumentRequirement).where(
                VerificationDocumentRequirement.purpose == purpose,
                VerificationDocumentRequirement.key == key,
            )
        )

    def add(self, requirement: VerificationDocumentRequirement) -> VerificationDocumentRequirement:
        self._db.add(requirement)
        self._db.commit()
        self._db.refresh(requirement)
        return requirement

    def save(self, requirement: VerificationDocumentRequirement) -> VerificationDocumentRequirement:
        self._db.commit()
        self._db.refresh(requirement)
        return requirement

    def delete(self, requirement: VerificationDocumentRequirement) -> None:
        self._db.delete(requirement)
        self._db.commit()
