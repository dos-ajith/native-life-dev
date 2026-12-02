from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.booking_refund import BookingRefund, BookingRefundStatus
from app.schemas.pagination import PaginationParams

REFRESH = {"populate_existing": True}


class BookingRefundRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, refund: BookingRefund) -> BookingRefund:
        self._db.add(refund)
        self._db.flush()
        return refund

    def get(self, refund_id: UUID) -> BookingRefund | None:
        return self._db.scalar(
            select(BookingRefund).where(BookingRefund.id == refund_id).execution_options(**REFRESH)
        )

    def for_booking(self, booking_id: UUID) -> BookingRefund | None:
        return self._db.scalar(
            select(BookingRefund)
            .where(BookingRefund.booking_id == booking_id)
            .execution_options(**REFRESH)
        )

    def list(
        self, status: BookingRefundStatus | None, params: PaginationParams
    ) -> tuple[list[BookingRefund], int]:
        filters = [BookingRefund.status == status] if status is not None else []
        total = (
            self._db.scalar(select(func.count()).select_from(BookingRefund).where(*filters)) or 0
        )
        items = self._db.scalars(
            select(BookingRefund)
            .where(*filters)
            .order_by(BookingRefund.created_at.desc(), BookingRefund.id)
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
            .execution_options(**REFRESH)
        ).all()
        return list(items), total

    def mark_refunded(
        self,
        refund_id: UUID,
        refund_amount: Decimal,
        charge_amount: Decimal,
        charge_tax_amount: Decimal,
        adjustment_reason: str | None,
        provider_refund_id: str,
        actor_id: UUID,
        now: datetime,
    ) -> bool:
        result = self._db.execute(
            update(BookingRefund)
            .where(
                BookingRefund.id == refund_id,
                BookingRefund.status == BookingRefundStatus.PENDING,
            )
            .values(
                status=BookingRefundStatus.REFUNDED,
                refund_amount=refund_amount,
                charge_amount=charge_amount,
                charge_tax_amount=charge_tax_amount,
                adjustment_reason=adjustment_reason,
                provider_refund_id=provider_refund_id,
                refunded_by=actor_id,
                refunded_at=now,
            )
        )
        return result.rowcount == 1  # type: ignore[attr-defined, no-any-return]
