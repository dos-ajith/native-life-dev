from uuid import UUID

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import Session, defer, joinedload

from app.models.delivery_request import DeliveryRequest
from app.models.escalation import Escalation
from app.models.gis_village import GisVillage
from app.models.offer import OfferKind
from app.schemas.escalation import EscalationListQuery, EscalationStatus
from app.schemas.pagination import PaginationParams


def _same_subject(kind: OfferKind, subject_id: UUID) -> ColumnElement[bool]:
    if kind != OfferKind.INSTANT_DELIVERY:
        return Escalation.subject_id == subject_id
    order_id = (
        select(DeliveryRequest.order_id).where(DeliveryRequest.id == subject_id).scalar_subquery()
    )
    return Escalation.subject_id.in_(
        select(DeliveryRequest.id).where(DeliveryRequest.order_id == order_id)
    )


class EscalationRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, escalation: Escalation) -> Escalation:
        self._db.add(escalation)
        self._db.flush()
        return escalation

    def get(self, escalation_id: UUID, for_update: bool = False) -> Escalation | None:
        statement = (
            select(Escalation)
            .where(Escalation.id == escalation_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return self._db.scalar(statement)

    def list_open_for_subject(self, kind: OfferKind, subject_id: UUID) -> list[Escalation]:
        return list(
            self._db.scalars(
                select(Escalation)
                .where(
                    Escalation.kind == kind,
                    Escalation.resolution.is_(None),
                    _same_subject(kind, subject_id),
                )
                .order_by(Escalation.created_at, Escalation.id)
                .with_for_update()
            )
        )

    def list_page(
        self, village_id: UUID | None, query: EscalationListQuery, params: PaginationParams
    ) -> tuple[list[Escalation], int]:
        conditions: list[ColumnElement[bool]] = [
            Escalation.resolution.is_(None)
            if query.status == EscalationStatus.OPEN
            else Escalation.resolution.is_not(None)
        ]
        if village_id is not None:
            conditions.append(Escalation.village_id == village_id)
        if query.village_id is not None:
            conditions.append(Escalation.village_id == query.village_id)
        if query.kind is not None:
            conditions.append(Escalation.kind == query.kind)
        total = self._db.scalar(select(func.count(Escalation.id)).where(*conditions)) or 0
        escalations = self._db.scalars(
            select(Escalation)
            .options(
                joinedload(Escalation.village).options(defer(GisVillage.geom)),
                joinedload(Escalation.resolved_by),
            )
            .where(*conditions)
            .order_by(
                func.coalesce(Escalation.resolved_at, Escalation.created_at).desc(), Escalation.id
            )
            .offset((params.page - 1) * params.page_size)
            .limit(params.page_size)
        )
        return list(escalations), total
