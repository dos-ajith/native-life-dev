from decimal import ROUND_HALF_UP, Decimal

KM_STEP = Decimal("0.01")


def rounded_km(distance_km: float) -> Decimal:
    return Decimal(str(distance_km)).quantize(KM_STEP, ROUND_HALF_UP)
