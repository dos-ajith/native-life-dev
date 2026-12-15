from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.publication_settings import RankingWeightsRead


class ParticipationSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    timeout_minutes: int
    commission_percent: Decimal
    ranking_weights: RankingWeightsRead
