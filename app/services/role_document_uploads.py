from collections.abc import Collection, Mapping
from dataclasses import dataclass, field

from fastapi import UploadFile

from app.core.exceptions import BusinessRuleError
from app.core.messages import AccountRoleMessages
from app.core.storage import upload_content_type, upload_size_bytes
from app.models.role_document_requirement import DocumentFormat, RoleDocumentRequirement
from app.models.verification_document_requirement import VerificationDocumentRequirement

BYTES_PER_MB = 1024 * 1024
FORMAT_CONTENT_TYPES = {
    DocumentFormat.PDF.value: "application/pdf",
    DocumentFormat.JPG.value: "image/jpeg",
    DocumentFormat.PNG.value: "image/png",
}


@dataclass(frozen=True)
class VerificationUploads:
    legacy: UploadFile | None = None
    keyed: Mapping[str, list[UploadFile]] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        return self.legacy is None and not self.keyed

    @property
    def uses_keys(self) -> bool:
        return bool(self.keyed)


def _field_error(key: str, code: str) -> dict[str, str]:
    return {"field": f"documents[{key}]", "code": code}


def ensure_file_allowed(
    requirement: RoleDocumentRequirement | VerificationDocumentRequirement, file: UploadFile
) -> None:
    allowed = {FORMAT_CONTENT_TYPES[item] for item in requirement.formats}
    if upload_content_type(file) not in allowed:
        raise BusinessRuleError(
            AccountRoleMessages.INVALID_DOCUMENT_FORMAT.format(
                label=requirement.label, formats=", ".join(requirement.formats)
            ),
            errors=[_field_error(requirement.key, "invalid_format")],
        )
    if upload_size_bytes(file) > requirement.max_size_mb * BYTES_PER_MB:
        raise BusinessRuleError(
            AccountRoleMessages.DOCUMENT_TOO_LARGE.format(
                label=requirement.label, max_size_mb=requirement.max_size_mb
            ),
            errors=[_field_error(requirement.key, "too_large")],
        )


def check_uploads(
    uploads: VerificationUploads,
    requirements: list[RoleDocumentRequirement],
    kept_keys: Collection[str] = (),
) -> None:
    if uploads.legacy is not None and uploads.uses_keys:
        raise BusinessRuleError(AccountRoleMessages.DOCUMENT_FIELDS_MIXED)
    if not uploads.uses_keys:
        return
    by_key = {requirement.key: requirement for requirement in requirements}
    for key, files in uploads.keyed.items():
        requirement = by_key.get(key)
        if requirement is None:
            raise BusinessRuleError(
                AccountRoleMessages.UNKNOWN_DOCUMENT.format(key=key),
                errors=[_field_error(key, "unknown_key")],
            )
        if len(files) > requirement.max_files:
            raise BusinessRuleError(
                AccountRoleMessages.TOO_MANY_FILES.format(
                    label=requirement.label, max_files=requirement.max_files
                ),
                errors=[_field_error(key, "too_many_files")],
            )
        for file in files:
            ensure_file_allowed(requirement, file)
    provided = set(uploads.keyed) | set(kept_keys)
    missing = [item for item in requirements if item.required and item.key not in provided]
    if missing:
        raise BusinessRuleError(
            AccountRoleMessages.REQUIRED_DOCUMENTS_MISSING.format(
                labels=", ".join(item.label for item in missing)
            ),
            errors=[_field_error(item.key, "required") for item in missing],
        )
