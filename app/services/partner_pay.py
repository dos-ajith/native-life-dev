from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.orm import Session

from app.core.activity_actions import ActivityAction
from app.core.config import get_settings
from app.core.timezone import naive_app_now
from app.models.delivery_request import DeliveryRequest
from app.models.delivery_route_run import DeliveryRouteRun
from app.models.earning import (
    DuesStatus,
    Earning,
    EarningBeneficiary,
    EarningPaymentMode,
    EarningSource,
    EarningStatus,
)
from app.models.order import Order, PaymentMethod
from app.models.user import User
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.earning_repository import EarningRepository
from app.services.activity_log_service import ActivityLogService
from app.services.delivery_partner_settings_service import (
    AMOUNT_STEP,
    DeliveryPartnerSettingsService,
)
from app.services.distance import rounded_km

ENTITY_TYPE = "earning"
ZERO = Decimal(0)


def run_reference(run: DeliveryRouteRun) -> str:
    return f"RUN-{run.run_date:%Y%m%d}-{run.id.hex[:8].upper()}"


class PartnerPay:
    def __init__(self, db: Session) -> None:
        self._earnings = EarningRepository(db)
        self._routes = DeliveryRouteRepository(db)
        self._settings = DeliveryPartnerSettingsService(db)
        self._activity_logs = ActivityLogService(db)

    def stage_instant(self, request: DeliveryRequest, order: Order) -> Earning | None:
        if not request.is_partner_matched or request.courier_id is None:
            return None
        cash = order.payment_method == PaymentMethod.CASH_ON_DELIVERY
        return self._stage(
            Earning(
                source_type=EarningSource.DELIVERY_REQUEST,
                delivery_request_id=request.id,
                user_id=request.courier_id,
                reference_number=order.order_number,
                currency=order.currency,
                payment_mode=EarningPaymentMode.CASH if cash else EarningPaymentMode.ONLINE,
            ),
            order.delivery_fee,
            request.cash_collected_amount or ZERO,
        )

    def stage_run(self, run: DeliveryRouteRun) -> Earning | None:
        if run.courier_id is None:
            return None
        distance_km = run.distance_km
        if distance_km is None:
            distance_km = rounded_km(self._routes.length_km(run.route_id))
        rate = self._settings.current().rate_per_km
        return self._stage(
            Earning(
                source_type=EarningSource.ROUTE_RUN,
                route_run_id=run.id,
                user_id=run.courier_id,
                reference_number=run_reference(run),
                currency=get_settings().default_currency,
                payment_mode=EarningPaymentMode.ONLINE,
            ),
            (distance_km * rate).quantize(AMOUNT_STEP, ROUND_HALF_UP),
        )

    def log(self, earning: Earning | None, actor: User | None) -> None:
        if earning is None:
            return
        self._activity_logs.log(
            actor=actor,
            action=ActivityAction.PARTNER_EARNING_RECORDED,
            entity_type=ENTITY_TYPE,
            entity_id=earning.id,
            metadata={
                "source_type": earning.source_type.value,
                "reference_number": earning.reference_number,
                "amount": str(earning.net_amount),
                "dues_amount": str(earning.dues_amount),
            },
        )

    def _stage(self, earning: Earning, amount: Decimal, dues: Decimal = ZERO) -> Earning | None:
        if amount <= ZERO and dues <= ZERO:
            return None
        earning.beneficiary_type = EarningBeneficiary.COURIER
        earning.gross_amount = amount
        earning.net_amount = amount
        earning.platform_fee_amount = ZERO
        earning.commission_amount = ZERO
        earning.gateway_charge_amount = ZERO
        earning.dues_amount = dues
        earning.dues_status = DuesStatus.OWED if dues > ZERO else None
        earning.status = EarningStatus.AVAILABLE
        earning.available_at = naive_app_now()
        return self._earnings.add(earning)
