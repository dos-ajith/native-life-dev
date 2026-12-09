from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.publication_settings import RankingWeightsRead


class DeliveryPartnerSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    service_radius_km: int
    offer_timeout_minutes: int
    auto_offline_minutes: int
    run_offer_lead_minutes: int
    rate_per_km: Decimal
    cash_in_hand_limit: Decimal
    ranking_weights: RankingWeightsRead
