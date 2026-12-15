from collections.abc import Sequence
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import DeliveryPartnerMessages
from app.core.timezone import naive_app_now
from app.models.delivery_partner_suspension import DeliveryPartnerSuspension
from app.models.offer import OfferKind
from app.models.rating import RatingSubject
from app.models.user import User
from app.repositories.delivery_partner_repository import DeliveryPartnerRepository
from app.repositories.delivery_partner_suspension_repository import (
    DeliveryPartnerSuspensionRepository,
)
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.delivery_vehicle_repository import DeliveryVehicleRepository
from app.repositories.earning_repository import EarningRepository
from app.repositories.partner_availability_repository import PartnerAvailabilityRepository
from app.repositories.rating_repository import RatingRepository
from app.repositories.role_management_repository import RoleManagementRepository
from app.schemas.delivery_partner import (
    DeliveryPartnerAdminRead,
    DeliveryPartnerDetailRead,
    DeliveryPartnerListQuery,
    DeliveryPartnerRead,
    DeliveryPartnerSuspensionHistoryRead,
    DeliveryPartnerSuspensionRead,
)
from app.schemas.delivery_vehicle import OwnDeliveryVehicleRead
from app.schemas.pagination import PaginationParams
from app.schemas.rating import RatingSummaryRead
from app.services.authorization_service import is_super_admin
from app.services.delivery_partner_scope import DeliveryPartnerScope
from app.services.delivery_partner_settings_service import DeliveryPartnerSettingsService
from app.services.delivery_partner_suspension_service import DeliveryPartnerSuspensionService
from app.services.offer_service import RESPONSE_HISTORY_WINDOW, OfferService
from app.services.partner_statement_service import PartnerStatementService

NO_CASH = Decimal(0)


def _admin(user: User | None) -> DeliveryPartnerAdminRead | None:
    if user is None:
        return None
    return DeliveryPartnerAdminRead(id=user.id, name=f"{user.first_name} {user.last_name}")


def _suspension(row: DeliveryPartnerSuspension) -> DeliveryPartnerSuspensionRead:
    return DeliveryPartnerSuspensionRead(
        reason=row.reason, suspended_at=row.created_at, suspended_by=_admin(row.suspended_by)
    )


def _past_suspension(row: DeliveryPartnerSuspension) -> DeliveryPartnerSuspensionHistoryRead:
    return DeliveryPartnerSuspensionHistoryRead(
        **_suspension(row).model_dump(),
        reactivated_at=row.reactivated_at,
        reactivated_by=_admin(row.reactivated_by),
        reactivation_reason=row.reactivation_reason,
    )


class DeliveryPartnerManagementService:
    def __init__(self, db: Session) -> None:
        self._partners = DeliveryPartnerRepository(db)
        self._scope = DeliveryPartnerScope(db)
        self._suspensions = DeliveryPartnerSuspensionRepository(db)
        self._suspending = DeliveryPartnerSuspensionService(db)
        self._availability = PartnerAvailabilityRepository(db)
        self._settings = DeliveryPartnerSettingsService(db)
        self._villages = RoleManagementRepository(db)
        self._ratings = RatingRepository(db)
        self._offers = OfferService(db)
        self._requests = DeliveryRequestRepository(db)
        self._earnings = EarningRepository(db)
        self._vehicles = DeliveryVehicleRepository(db)
        self._statements = PartnerStatementService(db)

    def list_page(
        self, admin: User, query: DeliveryPartnerListQuery, params: PaginationParams
    ) -> tuple[list[DeliveryPartnerRead], int]:
        village_id = query.village_id
        if not is_super_admin(admin):
            village_id = self._scope.village_of(admin)
            if village_id is None:
                return [], 0
        stale_before = self._settings.current().oldest_online_location(naive_app_now())
        partners, total = self._partners.search(query, village_id, stale_before, params)
        return self._reads(partners), total

    def get(self, partner_id: UUID, admin: User) -> DeliveryPartnerDetailRead:
        partner = self._visible(partner_id, admin)
        [summary] = self._reads([partner])
        return DeliveryPartnerDetailRead(
            **summary.model_dump(),
            rating=RatingSummaryRead.model_validate(
                self._ratings.summary(RatingSubject.DELIVERY_PARTNER, partner.id)
            ),
            statement=self._statements.statement(partner),
            vehicles=[
                OwnDeliveryVehicleRead.model_validate(vehicle)
                for vehicle in self._vehicles.list_by_user(partner.id)
            ],
            suspension_history=[
                _past_suspension(row) for row in self._suspensions.list_for_user(partner.id)
            ],
        )

    def suspend(self, partner_id: UUID, reason: str, admin: User) -> DeliveryPartnerDetailRead:
        self._suspending.suspend(self._visible(partner_id, admin), reason, admin)
        return self.get(partner_id, admin)

    def reactivate(self, partner_id: UUID, reason: str, admin: User) -> DeliveryPartnerDetailRead:
        self._suspending.reactivate(self._visible(partner_id, admin), reason, admin)
        return self.get(partner_id, admin)

    def _visible(self, partner_id: UUID, admin: User) -> User:
        partner = self._partners.get(partner_id)
        if partner is None or not self._scope.covers(admin, partner_id):
            raise NotFoundError(DeliveryPartnerMessages.NOT_FOUND)
        return partner

    def _reads(self, partners: Sequence[User]) -> list[DeliveryPartnerRead]:
        ids = [partner.id for partner in partners]
        now = naive_app_now()
        online = self._availability.online_user_ids(
            ids, self._settings.current().oldest_online_location(now)
        )
        on_a_job = self._availability.user_ids_on_a_job(ids)
        suspensions = self._suspensions.active_by_user(ids)
        villages = self._villages.primary_village_names(ids)
        averages = self._ratings.average_scores(RatingSubject.DELIVERY_PARTNER, ids)
        accepted = self._offers.accepted_counts(OfferKind.INSTANT_DELIVERY, ids)
        cancelled = self._requests.courier_cancellation_counts(ids, now - RESPONSE_HISTORY_WINDOW)
        platform_cash = self._earnings.courier_cash_in_hand(ids)
        promoter_cash = self._requests.promoter_cash_held_by(ids)
        reads = []
        for partner in partners:
            village_id, village_name = villages.get(partner.id, (None, None))
            suspension = suspensions.get(partner.id)
            reads.append(
                DeliveryPartnerRead(
                    id=partner.id,
                    name=f"{partner.first_name} {partner.last_name}",
                    email=partner.email,
                    phone=partner.phone,
                    village_id=village_id,
                    village_name=village_name,
                    is_online=partner.id in online,
                    on_a_job=partner.id in on_a_job,
                    suspension=_suspension(suspension) if suspension is not None else None,
                    average_rating=averages.get(partner.id),
                    accepted_orders=accepted.get(partner.id, 0),
                    cancelled_orders=cancelled.get(partner.id, 0),
                    platform_cash_in_hand=platform_cash.get(partner.id, NO_CASH),
                    promoter_cash_in_hand=promoter_cash.get(partner.id, NO_CASH),
                )
            )
        return reads
