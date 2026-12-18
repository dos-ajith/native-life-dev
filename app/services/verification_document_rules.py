from collections.abc import Collection, Mapping

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleError
from app.core.messages import VerificationDocumentMessages
from app.models.verification_document_requirement import (
    VerificationDocumentRequirement,
    VerificationPurpose,
)
from app.repositories.verification_document_requirement_repository import (
    VerificationDocumentRequirementRepository,
)
from app.services.role_document_uploads import ensure_file_allowed


class VerificationDocumentRules:
    def __init__(self, db: Session, purpose: VerificationPurpose) -> None:
        self._requirements = VerificationDocumentRequirementRepository(db)
        self._purpose = purpose

    def requirements(self) -> list[VerificationDocumentRequirement]:
        return self._requirements.list_for(self._purpose)

    def ensure_can_add(
        self, document_key: str, file: UploadFile, uploaded_keys: Collection[str | None]
    ) -> None:
        requirement = self._requirements.get_by_key(self._purpose, document_key)
        if requirement is None:
            raise BusinessRuleError(
                VerificationDocumentMessages.UNKNOWN_DOCUMENT.format(key=document_key)
            )
        if list(uploaded_keys).count(document_key) >= requirement.max_files:
            raise BusinessRuleError(
                VerificationDocumentMessages.TOO_MANY_FILES.format(
                    label=requirement.label, max_files=requirement.max_files
                )
            )
        ensure_file_allowed(requirement, file)

    def ensure_can_replace(self, files_by_key: Mapping[str, list[UploadFile]]) -> None:
        for key, files in files_by_key.items():
            for earlier_files, file in enumerate(files):
                self.ensure_can_add(key, file, [key] * earlier_files)


def missing_documents(
    requirements: list[VerificationDocumentRequirement], uploaded_keys: Collection[str | None]
) -> list[VerificationDocumentRequirement]:
    return [item for item in requirements if item.required and item.key not in uploaded_keys]


def described_items(
    items: Collection[str], document_item: str, missing: list[VerificationDocumentRequirement]
) -> str:
    labels = [document.label for document in missing]
    described = [item for item in items if item != document_item]
    return ", ".join([*described, *labels])
