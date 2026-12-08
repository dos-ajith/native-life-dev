from pydantic import BaseModel, ConfigDict


class RankingWeightsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    distance: int
    rating: int
    cancellations: int


class PublicationSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    max_distance_km: int
    timeout_minutes: int
    ranking_weights: RankingWeightsRead
