from decimal import Decimal

from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.dues_payment import DuesPayment
from app.models.earning import Earning, EarningBeneficiary
from app.models.notification import NotificationType
from app.models.user import User
from app.repositories.earning_repository import EarningRepository
from app.repositories.payout_repository import DuesPaymentRepository
from app.schemas.partner_statement import PartnerStatementRead
from app.schemas.payout import DuesPaymentRead
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService
from app.services.notification_service import NotificationService

ZERO = Decimal(0)


class PartnerStatementService:
    def __init__(self, db: Session) -> None:
        self._earnings = EarningRepository(db)
        self._payments = DuesPaymentRepository(db)
        self._settings = DeliveryPartnerSettingsService(db)
        self._notifications = NotificationService(db)

    def statement(self, actor: User) -> PartnerStatementRead:
        mine = Earning.user_id == actor.id
        earnings = sum(
            (
                row.net_amount
                for row in self._earnings.dues_credits(EarningBeneficiary.COURIER, mine)
            ),
            ZERO,
        )
        owed_rows = self._earnings.dues_owed(
            and_(mine, Earning.beneficiary_type == EarningBeneficiary.COURIER)
        )
        dues = sum((row.dues_amount for row in owed_rows), ZERO)
        cash_in_hand = self._earnings.courier_cash_in_hand([actor.id]).get(actor.id, ZERO)
        limit = self._settings.current().cash_in_hand_limit
        pending = self._payments.pending_for(
            and_(DuesPayment.user_id == actor.id, DuesPayment.business_id.is_(None))
        )
        return PartnerStatementRead(
            currency=get_settings().default_currency,
            earnings_available=earnings,
            dues_owed=dues,
            net_amount=earnings - dues,
            amount_to_pay=max(dues - earnings, ZERO),
            payout_due=max(earnings - dues, ZERO),
            cash_in_hand=cash_in_hand,
            cash_in_hand_limit=limit,
            instant_offers_blocked=cash_in_hand > limit,
            pending_payment=DuesPaymentRead.model_validate(pending) if pending else None,
        )

    def send_all(self) -> int:
        balances = self._earnings.partner_balances()
        for balance in balances:
            net = balance.earnings - balance.dues
            self._notifications.notify_partner_statement(
                balance.user_id,
                NotificationType.PARTNER_STATEMENT_PAYOUT
                if net >= ZERO
                else NotificationType.PARTNER_STATEMENT_TO_PAY,
                earnings=f"{balance.earnings} {balance.currency}",
                dues=f"{balance.dues} {balance.currency}",
                amount=f"{abs(net)} {balance.currency}",
            )
        return len(balances)
