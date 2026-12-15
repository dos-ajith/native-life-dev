from collections.abc import Collection
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, exists, func, select, update
from sqlalchemy.orm import Session

from app.models.offer import Offer, OfferKind, OfferStatus


class OfferRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(self, offer: Offer) -> Offer:
        self._db.add(offer)
        self._db.flush()
        return offer

    def get_pending(self, kind: OfferKind, subject_id: UUID) -> Offer | None:
        return self._db.scalar(
            select(Offer).where(
                Offer.kind == kind,
                Offer.subject_id == subject_id,
                Offer.status == OfferStatus.PENDING,
            )
        )

    def exists_for_subject(self, kind: OfferKind, subject_id: UUID) -> bool:
        return bool(
            self._db.scalar(
                select(exists().where(Offer.kind == kind, Offer.subject_id == subject_id))
            )
        )

    def was_offered(self, kind: OfferKind, subject_id: UUID, candidate_id: UUID) -> bool:
        return bool(
            self._db.scalar(
                select(
                    exists().where(
                        Offer.kind == kind,
                        Offer.subject_id == subject_id,
                        Offer.candidate_id == candidate_id,
                    )
                )
            )
        )

    def last_statuses(self, kind: OfferKind, subject_id: UUID) -> dict[UUID, OfferStatus]:
        rows = self._db.execute(
            select(Offer.candidate_id, Offer.business_id, Offer.status)
            .where(Offer.kind == kind, Offer.subject_id == subject_id)
            .order_by(Offer.offered_at)
        )
        return {business_id or candidate_id: status for candidate_id, business_id, status in rows}

    def list_pending_for_candidate(
        self, kind: OfferKind, candidate_id: UUID, now: datetime
    ) -> list[Offer]:
        return list(
            self._db.scalars(
                select(Offer)
                .where(
                    Offer.kind == kind,
                    Offer.candidate_id == candidate_id,
                    Offer.status == OfferStatus.PENDING,
                    Offer.expires_at > now,
                )
                .order_by(Offer.offered_at.desc(), Offer.id)
            )
        )

    def list_overdue(self, kinds: Collection[OfferKind], now: datetime) -> list[Offer]:
        return list(
            self._db.scalars(
                select(Offer)
                .where(
                    Offer.status == OfferStatus.PENDING,
                    Offer.kind.in_(kinds),
                    Offer.expires_at <= now,
                )
                .order_by(Offer.expires_at, Offer.id)
            )
        )

    def offered_candidate_ids(self, search_id: UUID) -> set[UUID]:
        return set(
            self._db.scalars(select(Offer.candidate_id).where(Offer.search_id == search_id))
        )

    def answer(
        self,
        kind: OfferKind,
        subject_id: UUID,
        candidate_id: UUID,
        status: OfferStatus,
        now: datetime,
    ) -> Offer | None:
        return self._close(
            status,
            now,
            Offer.kind == kind,
            Offer.subject_id == subject_id,
            Offer.candidate_id == candidate_id,
            Offer.expires_at > now,
        )

    def expire(self, offer_id: UUID, now: datetime) -> Offer | None:
        return self._close(
            OfferStatus.EXPIRED, now, Offer.id == offer_id, Offer.expires_at <= now
        )

    def withdraw(self, kind: OfferKind, subject_id: UUID, now: datetime) -> Offer | None:
        return self._close(
            OfferStatus.WITHDRAWN, now, Offer.kind == kind, Offer.subject_id == subject_id
        )

    def status_counts(
        self, kind: OfferKind, candidate_ids: Collection[UUID], since: datetime
    ) -> dict[tuple[UUID, OfferStatus], int]:
        statement = (
            select(Offer.candidate_id, Offer.status, func.count())
            .where(
                Offer.kind == kind,
                Offer.candidate_id.in_(candidate_ids),
                Offer.offered_at >= since,
            )
            .group_by(Offer.candidate_id, Offer.status)
        )
        return {
            (candidate_id, status): count
            for candidate_id, status, count in self._db.execute(statement)
        }

    def _close(
        self, status: OfferStatus, now: datetime, *conditions: ColumnElement[bool]
    ) -> Offer | None:
        statement = (
            update(Offer)
            .where(Offer.status == OfferStatus.PENDING, *conditions)
            .values(status=status, decided_at=now)
            .returning(Offer)
            .execution_options(synchronize_session=False, populate_existing=True)
        )
        return self._db.scalars(statement).first()
