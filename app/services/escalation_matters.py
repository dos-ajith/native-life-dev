from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.core.messages import EscalationMessages
from app.models.deal import Deal, DealStatus
from app.models.delivery_request import DeliveryRequest, DeliveryRequestStatus
from app.models.delivery_route import DeliveryRoute
from app.models.delivery_route_run import RouteRunStatus
from app.models.offer import OfferKind
from app.models.order import DeliveryOption, Order, OrderStatus
from app.models.user import User, UserStatus
from app.plugins.registry import PluginRegistry
from app.repositories.deal_repository import DealRepository
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_route_repository import DeliveryRouteRepository
from app.repositories.delivery_route_run_repository import DeliveryRouteRunRepository
from app.repositories.offer_repository import OfferRepository
from app.repositories.order_repository import OrderRepository
from app.schemas.escalation import (
    EscalationReason,
    EscalationStage,
    EscalationSubjectRead,
    EscalationSubjectType,
)
from app.services.deal_expiry_service import deal_clock_now
from app.services.deal_participation_search import DealParticipationSearch
from app.services.deal_publication_search import DealPublicationSearch
from app.services.deal_submission_service import DealSubmissionService, SearchPick
from app.services.instant_delivery_retry import InstantDeliveryRetry
from app.services.instant_delivery_search import InstantDeliverySearch
from app.services.offer_service import OfferCandidate
from app.services.route_run_offer_service import RouteRunOfferService
from app.services.route_run_search import RouteRunSearch


@dataclass(frozen=True)
class MatterState:
    subject: EscalationSubjectRead
    reason: EscalationReason
    stage: EscalationStage


class EscalationMatter(Protocol):
    def state(self, subject_id: UUID) -> MatterState: ...

    def candidates(self, subject_id: UUID) -> list[OfferCandidate]: ...

    def restart(self, subject_id: UUID, admin: User, picked_id: UUID | None) -> None: ...


class DealMatter:
    def __init__(
        self,
        db: Session,
        kind: OfferKind,
        reason: EscalationReason,
        search: DealPublicationSearch | DealParticipationSearch,
        registry: PluginRegistry | None,
    ) -> None:
        self._kind = kind
        self._reason = reason
        self._search = search
        self._deals = DealRepository(db)
        self._offers = OfferRepository(db)
        self._submissions = DealSubmissionService(db, registry=registry)

    def state(self, subject_id: UUID) -> MatterState:
        deal = self._deals.get_by_id(subject_id)
        return MatterState(
            subject=EscalationSubjectRead(
                type=EscalationSubjectType.DEAL,
                id=subject_id,
                name=deal.name if deal is not None else None,
            ),
            reason=self._reason,
            stage=self._stage(deal),
        )

    def candidates(self, subject_id: UUID) -> list[OfferCandidate]:
        return self._search.ranked_candidates(subject_id)

    def restart(self, subject_id: UUID, admin: User, picked_id: UUID | None) -> None:
        pick = SearchPick(self._kind, picked_id) if picked_id is not None else None
        self._submissions.resubmit_for_creator(subject_id, admin, pick)

    def _stage(self, deal: Deal | None) -> EscalationStage:
        if deal is None:
            return EscalationStage.ENDED
        if self._offers.get_pending(self._kind, deal.id) is not None:
            return EscalationStage.SEARCHING
        sells_for_business = (
            self._kind == OfferKind.DEAL_PARTICIPATION and deal.business_id is not None
        )
        if (
            deal.status != DealStatus.DRAFT
            or deal.creator.status != UserStatus.ACTIVE
            or sells_for_business
        ):
            return EscalationStage.ENDED
        return EscalationStage.WAITING


class InstantDeliveryMatter:
    def __init__(self, db: Session) -> None:
        self._requests = DeliveryRequestRepository(db)
        self._orders = OrderRepository(db)
        self._search = InstantDeliverySearch(db)
        self._retry = InstantDeliveryRetry(db)

    def state(self, subject_id: UUID) -> MatterState:
        request = self._requests.get(subject_id)
        order = self._order_of(request)
        cancelled = request is not None and request.courier_cancelled_at is not None
        return MatterState(
            subject=EscalationSubjectRead(
                type=EscalationSubjectType.ORDER,
                id=order.id if order is not None else None,
                name=order.order_number if order is not None else None,
            ),
            reason=(
                EscalationReason.PARTNER_CANCELLED
                if cancelled
                else EscalationReason.NO_DELIVERY_PARTNER
            ),
            stage=self._stage(order),
        )

    def candidates(self, subject_id: UUID) -> list[OfferCandidate]:
        order = self._order_of(self._requests.get(subject_id))
        return self._search.candidates_for(order) if order is not None else []

    def restart(self, subject_id: UUID, admin: User, picked_id: UUID | None) -> None:
        order = self._order_of(self._requests.get(subject_id))
        latest = self._requests.latest_for_order(order.id) if order is not None else None
        if latest is None or not self._retry.restart(latest, admin, picked_id):
            raise ConflictError(EscalationMessages.NOT_RETRYABLE)

    def _order_of(self, request: DeliveryRequest | None) -> Order | None:
        return self._orders.get(request.order_id) if request is not None else None

    def _stage(self, order: Order | None) -> EscalationStage:
        latest = self._requests.latest_for_order(order.id) if order is not None else None
        if (
            order is None
            or latest is None
            or not latest.is_partner_matched
            or order.status != OrderStatus.CONFIRMED
            or order.delivery_option != DeliveryOption.INSTANT
        ):
            return EscalationStage.ENDED
        if latest.status == DeliveryRequestStatus.REQUESTED:
            return EscalationStage.SEARCHING
        if latest.status == DeliveryRequestStatus.EXPIRED:
            return EscalationStage.WAITING
        return EscalationStage.ENDED


class RouteRunMatter:
    def __init__(self, db: Session) -> None:
        self._runs = DeliveryRouteRunRepository(db)
        self._routes = DeliveryRouteRepository(db)
        self._search = RouteRunSearch(db)
        self._offers = RouteRunOfferService(db)

    def state(self, subject_id: UUID) -> MatterState:
        route = self._route_of(subject_id)
        return MatterState(
            subject=EscalationSubjectRead(
                type=EscalationSubjectType.DELIVERY_ROUTE,
                id=route.id if route is not None else None,
                name=route.name if route is not None else None,
            ),
            reason=EscalationReason.NO_DELIVERY_PARTNER,
            stage=self._stage(subject_id),
        )

    def candidates(self, subject_id: UUID) -> list[OfferCandidate]:
        route = self._route_of(subject_id)
        return self._search.candidates_for(route) if route is not None else []

    def restart(self, subject_id: UUID, admin: User, picked_id: UUID | None) -> None:
        self._offers.retry_for_admin(subject_id, admin, picked_id)

    def _route_of(self, run_id: UUID) -> DeliveryRoute | None:
        run = self._runs.get(run_id)
        return self._routes.get_by_id(run.route_id) if run is not None else None

    def _stage(self, run_id: UUID) -> EscalationStage:
        run = self._runs.get(run_id)
        if run is None or run.run_date < deal_clock_now().date():
            return EscalationStage.ENDED
        if run.status == RouteRunStatus.OFFERING:
            return EscalationStage.SEARCHING
        if run.status == RouteRunStatus.UNASSIGNED:
            return EscalationStage.WAITING
        return EscalationStage.ENDED


def escalation_matters(
    db: Session, registry: PluginRegistry | None
) -> dict[OfferKind, EscalationMatter]:
    return {
        OfferKind.DEAL_PUBLICATION: DealMatter(
            db,
            OfferKind.DEAL_PUBLICATION,
            EscalationReason.NO_PROMOTER,
            DealPublicationSearch(db),
            registry,
        ),
        OfferKind.DEAL_PARTICIPATION: DealMatter(
            db,
            OfferKind.DEAL_PARTICIPATION,
            EscalationReason.NO_BUSINESS,
            DealParticipationSearch(db),
            registry,
        ),
        OfferKind.INSTANT_DELIVERY: InstantDeliveryMatter(db),
        OfferKind.ROUTE_RUN: RouteRunMatter(db),
    }
