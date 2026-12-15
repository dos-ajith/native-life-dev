from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models.user import UserStatus
from app.schemas.payout import PayoutRead
from app.schemas.role import RoleSummary

SEARCH_MIN_LENGTH = 2
SEARCH_MAX_LENGTH = 100
NOTE_MAX_LENGTH = 500
REASON_MIN_LENGTH = 3

Search = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=SEARCH_MIN_LENGTH, max_length=SEARCH_MAX_LENGTH
    ),
]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=NOTE_MAX_LENGTH)]
Reason = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=REASON_MIN_LENGTH, max_length=NOTE_MAX_LENGTH
    ),
]


class RoleManagementListQuery(BaseModel):
    model_config = ConfigDict(frozen=True)

    search: Search | None = Field(default=None, description="Name, email or phone.")
    role: str | None = Field(default=None, description="Role slug.")
    status: UserStatus | None = None
    pending_verification: bool | None = Field(
        default=None, description="True: waiting for a role approval. False: none waiting."
    )
    village_id: UUID | None = Field(default=None, description="Primary native place.")


class RoleUpgradeInput(BaseModel):
    role_id: UUID
    note: Note | None = None


class RoleDowngradeInput(BaseModel):
    reason: Reason


class RoleManagedUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    first_name: str
    last_name: str
    email: str | None
    phone: str | None
    status: UserStatus
    role: RoleSummary | None
    pending_role: RoleSummary | None
    village_id: UUID | None
    village_name: str | None
    role_assigned_at: datetime | None
    can_upgrade: bool
    can_downgrade: bool


class RoleDowngradeRead(RoleManagedUserRead):
    final_payout: PayoutRead | None = Field(
        default=None,
        description="Payout created for a removed Delivery Partner; already paid when it is 0.",
    )
    amount_owed: Decimal | None = Field(
        default=None, description="What a removed Delivery Partner still has to pay online."
    )
