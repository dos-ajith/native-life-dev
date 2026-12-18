from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.deal import (
    DELIVERY_OPTIONS_BY_DELIVERER,
    DealDeliveredBy,
    DealDeliveryOption,
    DealType,
)
from app.schemas.ai_draft import AIDraftDetails
from app.schemas.deal import (
    MAX_DEAL_ITEMS,
    DealDeliveryDetails,
    DealDescription,
    DealItemDescription,
    DealItemName,
    DealName,
    DealPickupLocation,
    DealUnit,
    Price,
    Quantity,
)

MISSING_PICKUP_OR_DELIVERY = "pickup_location_or_delivery_details"


class AIDealItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: DealItemName
    description: DealItemDescription | None = None
    unit: DealUnit | None = None
    quantity: Quantity | None = None
    original_price: Price | None = None
    deal_price: Price | None = None


class DealDraftDetails(AIDraftDetails):
    model_config = ConfigDict(extra="forbid")

    name: DealName | None = None
    deal_type: DealType | None = None
    category_id: UUID | None = None
    description: DealDescription | None = None
    min_joiners: Quantity | None = None
    starts_at: datetime | None = None
    valid_until: datetime | None = None
    pickup_location: DealPickupLocation | None = None
    delivery_details: DealDeliveryDetails | None = None
    delivered_by: DealDeliveredBy | None = None
    delivery_options: list[DealDeliveryOption] | None = Field(default=None, min_length=1)
    items: list[AIDealItem] | None = Field(default=None, min_length=1, max_length=MAX_DEAL_ITEMS)

    def chosen_delivery_options(self) -> list[DealDeliveryOption]:
        if self.delivered_by is None or self.delivery_options is None:
            return []
        allowed = DELIVERY_OPTIONS_BY_DELIVERER[self.delivered_by]
        return [option for option in self.delivery_options if option in allowed]

    def missing_fields(self) -> list[str]:
        required = ("name", "starts_at", "valid_until", "delivered_by", "items")
        missing = [field for field in required if getattr(self, field) is None]
        if self.deal_type is None and self.category_id is None:
            missing.append("deal_type")
        if self._needs_delivery_options():
            missing.append("delivery_options")
        if self.pickup_location is None and self.delivery_details is None:
            missing.append(MISSING_PICKUP_OR_DELIVERY)
        if (
            DealDeliveryOption.SELF_PICKUP in self.chosen_delivery_options()
            and self.pickup_location is None
        ):
            missing.append("pickup_location")
        return missing

    def creation_fields(self) -> dict[str, object]:
        fields = self.model_dump(exclude_none=True)
        fields["delivery_options"] = self.chosen_delivery_options()
        return fields

    def _needs_delivery_options(self) -> bool:
        if self.delivered_by is None:
            return self.delivery_options is None
        allowed = DELIVERY_OPTIONS_BY_DELIVERER[self.delivered_by]
        return bool(allowed) and not self.chosen_delivery_options()
