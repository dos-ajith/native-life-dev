from datetime import datetime
from uuid import UUID

from app.models.verification_document_requirement import VerificationPurpose
from app.schemas.role_document import RoleDocumentCreate, RoleDocumentRead, RoleDocumentUpdate


class VerificationDocumentCreate(RoleDocumentCreate):
    pass


class VerificationDocumentUpdate(RoleDocumentUpdate):
    pass


class VerificationDocumentRead(RoleDocumentRead):
    pass


class VerificationDocumentAdminRead(VerificationDocumentRead):
    id: UUID
    purpose: VerificationPurpose
    sort_order: int
    created_at: datetime
    updated_at: datetime
