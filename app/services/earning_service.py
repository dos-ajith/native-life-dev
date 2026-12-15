from uuid import UUID

from sqlalchemy import ColumnElement
from sqlalchemy.orm import Session

from app.models.earning import Earning, EarningBeneficiary
from app.models.payout import PayeeType
from app.models.user import User
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.earning_repository import EarningRepository, query_filters
from app.schemas.earning import (
    AdminEarningListQuery,
    EarningDayRead,
    EarningDeliveryRead,
    EarningGroupBy,
    EarningListQuery,
    EarningRead,
    EarningSummaryQuery,
    EarningSummaryRead,
    EarningTotalsRead,
)
from app.schemas.pagination import PaginationParams
from app.services.business_service import BusinessService
from app.services.payees import BENEFICIARIES_BY_PAYEE

PERSONAL_BENEFICIARIES = (
    EarningBeneficiary.PROMOTER,
    EarningBeneficiary.PROMOTER_COMMISSION,
    EarningBeneficiary.NATIVE_ADMIN,
    EarningBeneficiary.INDIVIDUAL_SELLER,
    EarningBeneficiary.COURIER,
)
DELIVERY_BENEFICIARIES = frozenset({EarningBeneficiary.PROMOTER, EarningBeneficiary.COURIER})


def _personal_scope(user_id: UUID) -> list[ColumnElement[bool]]:
    return [Earning.user_id == user_id, Earning.beneficiary_type.in_(PERSONAL_BENEFICIARIES)]


def _business_scope(business_id: UUID) -> list[ColumnElement[bool]]:
    return [
        Earning.business_id == business_id,
        Earning.beneficiary_type.in_(BENEFICIARIES_BY_PAYEE[PayeeType.BUSINESS]),
    ]


def _admin_scope(query: AdminEarningListQuery) -> list[ColumnElement[bool]]:
    filters: list[ColumnElement[bool]] = []
    if query.beneficiary_type is not None:
        filters.append(Earning.beneficiary_type == query.beneficiary_type)
    if query.business_id is not None:
        filters.append(Earning.business_id == query.business_id)
    if query.user_id is not None:
        filters.append(Earning.user_id == query.user_id)
    return filters


class EarningService:
    def __init__(self, db: Session) -> None:
        self._earnings = EarningRepository(db)
        self._delivery_requests = DeliveryRequestRepository(db)
        self._businesses = BusinessService(db)

    def list_mine(
        self, actor: User, query: EarningListQuery, params: PaginationParams
    ) -> tuple[list[EarningRead], int]:
        return self._page(_personal_scope(actor.id) + query_filters(query), params)

    def summary_mine(self, actor: User, query: EarningSummaryQuery) -> EarningSummaryRead:
        filters = _personal_scope(actor.id) + query_filters(query)
        summary = self._summary(filters)
        if query.group_by == EarningGroupBy.DAY:
            summary.daily = [
                EarningDayRead.model_validate(day, from_attributes=True)
                for day in self._earnings.daily_totals(filters)
            ]
        return summary

    def list_for_business(
        self, business_id: UUID, actor: User, query: EarningListQuery, params: PaginationParams
    ) -> tuple[list[EarningRead], int]:
        business = self._businesses.get_for_actor(business_id, actor)
        return self._page(_business_scope(business.id) + query_filters(query), params)

    def summary_for_business(
        self, business_id: UUID, actor: User, query: EarningListQuery
    ) -> EarningSummaryRead:
        business = self._businesses.get_for_actor(business_id, actor)
        return self._summary(_business_scope(business.id) + query_filters(query))

    def list_all(
        self, query: AdminEarningListQuery, params: PaginationParams
    ) -> tuple[list[EarningRead], int]:
        return self._page(_admin_scope(query) + query_filters(query), params)

    def summary_all(self, query: AdminEarningListQuery) -> EarningSummaryRead:
        return self._summary(_admin_scope(query) + query_filters(query))

    def _page(
        self, filters: list[ColumnElement[bool]], params: PaginationParams
    ) -> tuple[list[EarningRead], int]:
        rows, total = self._earnings.page(filters, params)
        deliveries = self._deliveries_for(rows)
        reads = []
        for row in rows:
            read = EarningRead.model_validate(row)
            if row.beneficiary_type in DELIVERY_BENEFICIARIES and row.order_id is not None:
                read.delivery = deliveries.get(row.order_id)
            reads.append(read)
        return reads, total

    def _deliveries_for(self, rows: list[Earning]) -> dict[UUID, EarningDeliveryRead]:
        order_ids = {
            row.order_id
            for row in rows
            if row.beneficiary_type in DELIVERY_BENEFICIARIES and row.order_id is not None
        }
        return {
            order.id: EarningDeliveryRead(
                request_id=request.id,
                option=request.option,
                customer_name=order.customer_name,
                delivered_at=request.delivered_at,
                delivered_by_id=request.delivered_by_id,
            )
            for request, order in self._delivery_requests.delivered_with_orders(order_ids)
        }

    def _summary(self, filters: list[ColumnElement[bool]]) -> EarningSummaryRead:
        return EarningSummaryRead(
            totals=[
                EarningTotalsRead.model_validate(totals, from_attributes=True)
                for totals in self._earnings.totals(filters)
            ]
        )
