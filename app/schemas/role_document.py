import re
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.messages import RoleDocumentMessages
from app.models.role_document_requirement import (
    DOCUMENT_HINT_LENGTH,
    DOCUMENT_KEY_LENGTH,
    DOCUMENT_LABEL_LENGTH,
    DocumentFormat,
)
from app.schemas.base import BaseReadSchema
from app.schemas.validators import NonBlankStr

DOCUMENT_KEY_PATTERN = r"^[a-z][a-z0-9_]*$"
MIN_SIZE_MB = 1
MAX_SIZE_MB = 10
DEFAULT_SIZE_MB = 5
MIN_FILES = 1
MAX_FILES = 5
DEFAULT_FILES = 1

DocumentLabel = Annotated[NonBlankStr, Field(max_length=DOCUMENT_LABEL_LENGTH)]
DocumentHint = Annotated[NonBlankStr, Field(max_length=DOCUMENT_HINT_LENGTH)]
DocumentFormats = Annotated[list[DocumentFormat], Field(min_length=1)]
DocumentSizeMb = Annotated[int, Field(ge=MIN_SIZE_MB, le=MAX_SIZE_MB)]
DocumentFiles = Annotated[int, Field(ge=MIN_FILES, le=MAX_FILES)]


def _unique_formats(formats: list[DocumentFormat] | None) -> list[DocumentFormat] | None:
    if formats is not None and len(set(formats)) != len(formats):
        raise ValueError(RoleDocumentMessages.FORMATS_DUPLICATED)
    return formats


class RoleDocumentCreate(BaseModel):
    key: Annotated[str, Field(min_length=1, max_length=DOCUMENT_KEY_LENGTH)]
    label: DocumentLabel
    hint: DocumentHint | None = None
    required: bool = True
    formats: DocumentFormats
    max_size_mb: DocumentSizeMb = DEFAULT_SIZE_MB
    max_files: DocumentFiles = DEFAULT_FILES
    sort_order: int = 0

    @field_validator("key")
    @classmethod
    def _check_key(cls, value: str) -> str:
        if re.fullmatch(DOCUMENT_KEY_PATTERN, value) is None:
            raise ValueError(RoleDocumentMessages.KEY_INVALID)
        return value

    _check_formats = field_validator("formats")(_unique_formats)


class RoleDocumentUpdate(BaseModel):
    label: DocumentLabel | None = None
    hint: DocumentHint | None = None
    required: bool | None = None
    formats: DocumentFormats | None = None
    max_size_mb: DocumentSizeMb | None = None
    max_files: DocumentFiles | None = None
    sort_order: int | None = None

    _check_formats = field_validator("formats")(_unique_formats)


class RoleDocumentAdminRead(BaseReadSchema):
    id: UUID
    role_id: UUID
    key: str
    label: str
    hint: str | None
    required: bool
    formats: list[str]
    max_size_mb: int
    max_files: int
    sort_order: int
    created_at: datetime
    updated_at: datetime


class RoleDocumentRead(BaseReadSchema):
    key: str
    label: str
    hint: str | None
    required: bool
    formats: list[str]
    max_size_mb: int
    max_files: int
