from decimal import Decimal

from pydantic import BaseModel

from app.schemas.payout import DuesPaymentRead


class PartnerStatementRead(BaseModel):
    currency: str
    earnings_available: Decimal
    dues_owed: Decimal
    net_amount: Decimal
    amount_to_pay: Decimal
    payout_due: Decimal
    cash_in_hand: Decimal
    cash_in_hand_limit: Decimal
    instant_offers_blocked: bool
    pending_payment: DuesPaymentRead | None
