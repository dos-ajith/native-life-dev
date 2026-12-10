from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field

from app.schemas.courier import RouteRunRead, RunPartnerRead
from app.schemas.validators import NonBlankStr

OVERRIDE_REASON_LENGTH = 1000

OverrideReason = Annotated[NonBlankStr, Field(max_length=OVERRIDE_REASON_LENGTH)]


class RouteRunAwaitingCashRead(RouteRunRead):
    route_name: str
    promoter: RunPartnerRead
    cash_in_hand: Decimal
    collection_count: int


class RouteRunFinishOverride(BaseModel):
    reason: OverrideReason
