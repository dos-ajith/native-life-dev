from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import ConflictError, NotFoundError
from app.core.messages import VerificationDocumentMessages
from app.models.user import User
from app.models.verification_document_requirement import (
    VerificationDocumentRequirement,
    VerificationPurpose,
)
from app.repositories.verification_document_requirement_repository import (
    VerificationDocumentRequirementRepository,
)
from app.schemas.verification_document import (
    VerificationDocumentCreate,
    VerificationDocumentUpdate,
)
from app.services.activity_log_service import ActivityLogService

ENTITY_TYPE = "verification_document_requirement"
NULLABLE_FIELDS = frozenset({"hint"})


class VerificationDocumentService:
    def __init__(self, db: Session) -> None:
        self._requirements = VerificationDocumentRequirementRepository(db)
        self._activity_logs = ActivityLogService(db)

    def list_for(self, purpose: VerificationPurpose) -> list[VerificationDocumentRequirement]:
        return self._requirements.list_for(purpose)

    def create(
        self, purpose: VerificationPurpose, payload: VerificationDocumentCreate, actor: User
    ) -> VerificationDocumentRequirement:
        if self._requirements.get_by_key(purpose, payload.key) is not None:
            raise ConflictError(VerificationDocumentMessages.KEY_ALREADY_USED)
        data = payload.model_dump()
        data["formats"] = [item.value for item in payload.formats]
        requirement = self._requirements.add(
            VerificationDocumentRequirement(purpose=purpose, **data)
        )
        self._log(actor, ActivityAction.VERIFICATION_DOCUMENT_CREATED, requirement)
        return requirement

    def update(
        self,
        purpose: VerificationPurpose,
        requirement_id: UUID,
        payload: VerificationDocumentUpdate,
        actor: User,
    ) -> VerificationDocumentRequirement:
        requirement = self._get(purpose, requirement_id)
        changes = {
            field: value
            for field, value in payload.model_dump(exclude_unset=True).items()
            if value is not None or field in NULLABLE_FIELDS
        }
        if payload.formats is not None:
            changes["formats"] = [item.value for item in payload.formats]
        for field, value in changes.items():
            setattr(requirement, field, value)
        saved = self._requirements.save(requirement)
        self._log(
            actor,
            ActivityAction.VERIFICATION_DOCUMENT_UPDATED,
            saved,
            {"updated_fields": sorted(changes)},
        )
        return saved

    def delete(self, purpose: VerificationPurpose, requirement_id: UUID, actor: User) -> None:
        requirement = self._get(purpose, requirement_id)
        key = requirement.key
        self._requirements.delete(requirement)
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.VERIFICATION_DOCUMENT_DELETED,
            entity_type=ENTITY_TYPE,
            entity_id=requirement_id,
            metadata={"purpose": purpose.value, "key": key},
        )

    def _get(
        self, purpose: VerificationPurpose, requirement_id: UUID
    ) -> VerificationDocumentRequirement:
        requirement = self._requirements.get_by_id(requirement_id)
        if requirement is None or requirement.purpose != purpose:
            raise NotFoundError(VerificationDocumentMessages.NOT_FOUND)
        return requirement

    def _log(
        self,
        actor: User,
        action: str,
        requirement: VerificationDocumentRequirement,
        extra: dict[str, object] | None = None,
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=requirement.id,
            metadata={
                "purpose": requirement.purpose.value,
                "key": requirement.key,
                **(extra or {}),
            },
        )
