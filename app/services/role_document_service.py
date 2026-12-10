from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.core.messages import RoleDocumentMessages
from app.core.permissions import VERIFIED_ACCOUNT_ROLE_SLUGS, RoleSlug
from app.models.role import Role
from app.models.role_document_requirement import DocumentFormat, RoleDocumentRequirement
from app.models.user import User
from app.repositories.role_document_requirement_repository import (
    RoleDocumentRequirementRepository,
)
from app.repositories.role_repository import RoleRepository
from app.schemas.role_document import (
    DEFAULT_FILES,
    DEFAULT_SIZE_MB,
    RoleDocumentCreate,
    RoleDocumentRead,
    RoleDocumentUpdate,
)
from app.services.activity_log_service import ActivityLogService

ENTITY_TYPE = "role_document_requirement"
NULLABLE_FIELDS = frozenset({"hint"})


@dataclass(frozen=True)
class StartingDocument:
    role_slug: str
    key: str
    label: str
    hint: str
    required: bool


STARTING_DOCUMENTS = (
    StartingDocument(
        RoleSlug.PROMOTER,
        "id_proof",
        "ID proof",
        "Voter ID, passport, PAN card or driving licence",
        True,
    ),
    StartingDocument(
        RoleSlug.CLUB_COMMUNITY,
        "club_registration",
        "Club registration certificate",
        "Registration certificate or a letter from the club",
        True,
    ),
    StartingDocument(
        RoleSlug.BUSINESS_SERVICE_PROVIDER,
        "trade_licence",
        "Trade licence",
        "Issued by your local body",
        True,
    ),
    StartingDocument(
        RoleSlug.BUSINESS_SERVICE_PROVIDER,
        "gst_certificate",
        "GST certificate",
        "Only if your business is GST registered",
        False,
    ),
    StartingDocument(
        RoleSlug.DELIVERY_PARTNER,
        "driving_licence",
        "Driving licence",
        "A valid licence for the vehicle you will use",
        True,
    ),
)


def starting_requirements(role: Role) -> list[RoleDocumentRequirement]:
    documents = [document for document in STARTING_DOCUMENTS if document.role_slug == role.slug]
    return [
        RoleDocumentRequirement(
            role_id=role.id,
            key=document.key,
            label=document.label,
            hint=document.hint,
            required=document.required,
            formats=[member.value for member in DocumentFormat],
            max_size_mb=DEFAULT_SIZE_MB,
            max_files=DEFAULT_FILES,
            sort_order=order,
        )
        for order, document in enumerate(documents)
    ]


class RoleDocumentService:
    def __init__(self, db: Session) -> None:
        self._requirements = RoleDocumentRequirementRepository(db)
        self._roles = RoleRepository(db)
        self._activity_logs = ActivityLogService(db)

    def for_roles(self, roles: Sequence[Role]) -> dict[UUID, list[RoleDocumentRead]]:
        grouped: dict[UUID, list[RoleDocumentRead]] = {role.id: [] for role in roles}
        for requirement in self._requirements.list_for_roles([role.id for role in roles]):
            grouped[requirement.role_id].append(RoleDocumentRead.model_validate(requirement))
        return grouped

    def list_for_role(self, role_id: UUID) -> list[RoleDocumentRequirement]:
        role = self._verifiable_role(role_id)
        return self._requirements.list_for_role(role.id)

    def create(
        self, role_id: UUID, payload: RoleDocumentCreate, actor: User
    ) -> RoleDocumentRequirement:
        role = self._verifiable_role(role_id)
        if self._requirements.key_exists(role.id, payload.key):
            raise ConflictError(RoleDocumentMessages.KEY_ALREADY_USED)
        data = payload.model_dump()
        data["formats"] = [item.value for item in payload.formats]
        requirement = self._requirements.add(RoleDocumentRequirement(role_id=role.id, **data))
        self._log(actor, ActivityAction.ROLE_DOCUMENT_CREATED, requirement, role)
        return requirement

    def update(
        self, role_id: UUID, requirement_id: UUID, payload: RoleDocumentUpdate, actor: User
    ) -> RoleDocumentRequirement:
        role = self._verifiable_role(role_id)
        requirement = self._get(role.id, requirement_id)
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
            ActivityAction.ROLE_DOCUMENT_UPDATED,
            saved,
            role,
            {"updated_fields": sorted(changes)},
        )
        return saved

    def delete(self, role_id: UUID, requirement_id: UUID, actor: User) -> None:
        role = self._verifiable_role(role_id)
        requirement = self._get(role.id, requirement_id)
        entity_id, key = requirement.id, requirement.key
        self._requirements.delete(requirement)
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.ROLE_DOCUMENT_DELETED,
            entity_type=ENTITY_TYPE,
            entity_id=entity_id,
            metadata={"role_slug": role.slug, "key": key},
        )

    def _verifiable_role(self, role_id: UUID) -> Role:
        role = self._roles.get_by_id(role_id)
        if role is None:
            raise NotFoundError(RoleDocumentMessages.ROLE_NOT_FOUND)
        if role.slug not in VERIFIED_ACCOUNT_ROLE_SLUGS:
            raise BusinessRuleError(RoleDocumentMessages.ROLE_NOT_VERIFIABLE)
        return role

    def _get(self, role_id: UUID, requirement_id: UUID) -> RoleDocumentRequirement:
        requirement = self._requirements.get_by_id(requirement_id)
        if requirement is None or requirement.role_id != role_id:
            raise NotFoundError(RoleDocumentMessages.NOT_FOUND)
        return requirement

    def _log(
        self,
        actor: User,
        action: str,
        requirement: RoleDocumentRequirement,
        role: Role,
        extra: dict[str, object] | None = None,
    ) -> None:
        self._activity_logs.log(
            actor=actor,
            action=action,
            entity_type=ENTITY_TYPE,
            entity_id=requirement.id,
            metadata={"role_slug": role.slug, "key": requirement.key, **(extra or {})},
        )
