from datetime import datetime
from typing import TYPE_CHECKING, Annotated

from pydantic import BaseModel, Field

from app.models.promoter_location import LABEL_LENGTH
from app.schemas.base import BaseReadSchema
from app.schemas.post import Latitude, Longitude
from app.schemas.validators import NonBlankStr

if TYPE_CHECKING:
    from app.models.promoter_location import PromoterLocation

PromoterLocationLabel = Annotated[NonBlankStr, Field(max_length=LABEL_LENGTH)]


class PromoterLocationSave(BaseModel):
    latitude: Latitude
    longitude: Longitude
    label: PromoterLocationLabel | None = None


class PromoterLocationRead(BaseReadSchema):
    latitude: float
    longitude: float
    label: str | None
    updated_at: datetime

    @classmethod
    def from_location(cls, location: "PromoterLocation") -> "PromoterLocationRead":
        return cls(
            latitude=location.latitude,
            longitude=location.longitude,
            label=location.label,
            updated_at=location.updated_at,
        )
