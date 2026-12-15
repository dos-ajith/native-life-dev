from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.delivery_partner_suspension import SUSPENSION_REASON_LENGTH
from app.schemas.delivery_vehicle import OwnDeliveryVehicleRead
from app.schemas.partner_statement import PartnerStatementRead
from app.schemas.rating import RatingSummaryRead
from app.schemas.validators import NonBlankStr


class DeliveryPartnerListQuery(BaseModel):
    search: str | None = None
    suspended: bool | None = None
    online: bool | None = None
    village_id: UUID | None = None


class DeliveryPartnerStatusChange(BaseModel):
    reason: Annotated[NonBlankStr, Field(max_length=SUSPENSION_REASON_LENGTH)]


class DeliveryPartnerAdminRead(BaseModel):
    id: UUID
    name: str


class DeliveryPartnerSuspensionRead(BaseModel):
    reason: str
    suspended_at: datetime
    suspended_by: DeliveryPartnerAdminRead | None


class DeliveryPartnerSuspensionHistoryRead(DeliveryPartnerSuspensionRead):
    reactivated_at: datetime | None
    reactivated_by: DeliveryPartnerAdminRead | None
    reactivation_reason: str | None


class DeliveryPartnerRead(BaseModel):
    id: UUID
    name: str
    email: str | None
    phone: str | None
    village_id: UUID | None
    village_name: str | None
    is_online: bool
    on_a_job: bool
    suspension: DeliveryPartnerSuspensionRead | None
    average_rating: float | None
    accepted_orders: int
    cancelled_orders: int
    platform_cash_in_hand: Decimal
    promoter_cash_in_hand: Decimal


class DeliveryPartnerDetailRead(DeliveryPartnerRead):
    rating: RatingSummaryRead
    statement: PartnerStatementRead
    vehicles: list[OwnDeliveryVehicleRead]
    suspension_history: list[DeliveryPartnerSuspensionHistoryRead]
