import logging
from collections.abc import Callable
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.core.messages import NotificationMessages
from app.core.permissions import (
    ADMIN_ROLE_SLUGS,
    PROMOTER_REVIEW_ROLE_SLUGS,
    PermissionName,
    RoleSlug,
)
from app.models.notification import Notification, NotificationType
from app.models.post import Post
from app.models.post_comment import PostComment
from app.models.user import User
from app.models.user_notification_settings import UserNotificationSettings
from app.realtime.events import RealtimeEvent, RealtimeEventType
from app.realtime.publisher import RealtimePublisher, get_realtime_publisher
from app.repositories.delivery_request_repository import DeliveryRequestRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.user_notification_settings_repository import (
    UserNotificationSettingsRepository,
)
from app.repositories.user_repository import UserRepository
from app.schemas.notification import NotificationRead
from app.schemas.pagination import PaginationParams
from app.services.authorization_service import is_super_admin
from app.services.push_publisher import PushPublisher, get_push_publisher
from app.services.push_sender import PushMessage

logger = logging.getLogger("app.notification")

ROLE_UPGRADE_REQUEST_ENTITY_TYPE = "role_upgrade_request"
ROLE_NAME_METADATA_KEY = "role_name"
USER_ENTITY_TYPE = "user"
CATEGORY_ENTITY_TYPE = "category"
CATEGORY_NAME_METADATA_KEY = "category_name"
REVIEW_NOTE_METADATA_KEY = "review_note"
COMMUNITY_ENTITY_TYPE = "community"
COMMUNITY_NAME_METADATA_KEY = "community_name"
BUSINESS_ENTITY_TYPE = "business"
BUSINESS_NAME_METADATA_KEY = "business_name"
DELIVERY_VEHICLE_ENTITY_TYPE = "delivery_vehicle"
PARTNER_AVAILABILITY_ENTITY_TYPE = "partner_availability"
PARTNER_STATEMENT_ENTITY_TYPE = "partner_statement"
VEHICLE_NAME_METADATA_KEY = "vehicle_name"
DEAL_ENTITY_TYPE = "deal"
ORDER_ENTITY_TYPE = "order"
BOOKING_ENTITY_TYPE = "booking"
RATING_ENTITY_TYPE = "rating"
RATING_REPORT_ENTITY_TYPE = "rating_report"
BOOKING_REFUND_ENTITY_TYPE = "booking_refund"
DEAL_NAME_METADATA_KEY = "deal_name"
PLUGIN_ITEM_NAME_METADATA_KEY = "plugin_item_name"
DELIVERY_ENTITY_TYPE = "delivery_request"
ORDER_NUMBER_METADATA_KEY = "order_number"
EARNINGS_METADATA_KEY = "earnings"
DUES_METADATA_KEY = "dues"
AMOUNT_METADATA_KEY = "amount"
HANDOVER_OTP_METADATA_KEY = "handover_otp"
DELIVERY_DATE_METADATA_KEY = "delivery_date"
ROUTE_NAME_METADATA_KEY = "route_name"
STOP_COUNT_METADATA_KEY = "stop_count"
DELIVERY_ROUTE_ENTITY_TYPE = "delivery_route"
DELIVERY_CASH_HANDOVER_ENTITY_TYPE = "delivery_cash_handover"
COLLECTION_COUNT_METADATA_KEY = "collection_count"
LOST_FOUND_ENTITY_TYPE = "lost_found_item"
LOST_ITEM_KIND = "lost"
ITEM_TITLE_METADATA_KEY = "item_title"
ITEM_KIND_METADATA_KEY = "item_kind"
RESPONSE_NOTE_METADATA_KEY = "response_note"
PUSH_NOTIFICATION_ID_KEY = "notification_id"
PUSH_TYPE_KEY = "type"
PUSH_ENTITY_TYPE_KEY = "entity_type"
PUSH_ENTITY_ID_KEY = "entity_id"
LOST_FOUND_RESPONSE_TYPES = (
    NotificationType.LOST_FOUND_FOUND,
    NotificationType.LOST_FOUND_CLAIMED,
)

NOTIFICATION_MESSAGE_TEMPLATES = {
    NotificationType.USER_FOLLOWED: NotificationMessages.USER_FOLLOWED,
    NotificationType.FOLLOW_REQUESTED: NotificationMessages.FOLLOW_REQUESTED,
    NotificationType.FOLLOW_REQUEST_ACCEPTED: NotificationMessages.FOLLOW_REQUEST_ACCEPTED,
    NotificationType.POST_LIKED: NotificationMessages.POST_LIKED,
    NotificationType.POST_COMMENTED: NotificationMessages.POST_COMMENTED,
    NotificationType.COMMENT_LIKED: NotificationMessages.COMMENT_LIKED,
    NotificationType.ROLE_UPGRADE_REQUESTED: NotificationMessages.ROLE_UPGRADE_REQUESTED,
    NotificationType.ROLE_UPGRADE_APPROVED: NotificationMessages.ROLE_UPGRADE_APPROVED,
    NotificationType.ROLE_UPGRADE_REJECTED: NotificationMessages.ROLE_UPGRADE_REJECTED,
    NotificationType.CATEGORY_SUGGESTED: NotificationMessages.CATEGORY_SUGGESTED,
    NotificationType.CATEGORY_APPROVED: NotificationMessages.CATEGORY_APPROVED,
    NotificationType.CATEGORY_REJECTED: NotificationMessages.CATEGORY_REJECTED,
    NotificationType.BUSINESS_SUBMITTED: NotificationMessages.BUSINESS_SUBMITTED,
    NotificationType.BUSINESS_APPROVED: NotificationMessages.BUSINESS_APPROVED,
    NotificationType.BUSINESS_REJECTED: NotificationMessages.BUSINESS_REJECTED,
    NotificationType.BUSINESS_LOCATION_REQUIRED: NotificationMessages.BUSINESS_LOCATION_REQUIRED,
    NotificationType.SELLER_VERIFICATION_SUBMITTED: (
        NotificationMessages.SELLER_VERIFICATION_SUBMITTED
    ),
    NotificationType.SELLER_VERIFICATION_APPROVED: (
        NotificationMessages.SELLER_VERIFICATION_APPROVED
    ),
    NotificationType.SELLER_VERIFICATION_NEEDS_CHANGE: (
        NotificationMessages.SELLER_VERIFICATION_NEEDS_CHANGE
    ),
    NotificationType.FARM_VERIFICATION_SUBMITTED: (
        NotificationMessages.FARM_VERIFICATION_SUBMITTED
    ),
    NotificationType.FARM_VERIFICATION_APPROVED: (NotificationMessages.FARM_VERIFICATION_APPROVED),
    NotificationType.FARM_VERIFICATION_NEEDS_CHANGE: (
        NotificationMessages.FARM_VERIFICATION_NEEDS_CHANGE
    ),
    NotificationType.DELIVERY_VEHICLE_SUBMITTED: NotificationMessages.DELIVERY_VEHICLE_SUBMITTED,
    NotificationType.DELIVERY_VEHICLE_VERIFIED: NotificationMessages.DELIVERY_VEHICLE_VERIFIED,
    NotificationType.DELIVERY_VEHICLE_REJECTED: NotificationMessages.DELIVERY_VEHICLE_REJECTED,
    NotificationType.DELIVERY_OFFERED: NotificationMessages.DELIVERY_OFFERED,
    NotificationType.DELIVERY_PARTNER_CANCELLED: NotificationMessages.DELIVERY_PARTNER_CANCELLED,
    NotificationType.DELIVERY_PARTNER_CANCELLED_REFUND_DUE: (
        NotificationMessages.DELIVERY_PARTNER_CANCELLED_REFUND_DUE
    ),
    NotificationType.DELIVERY_NO_PARTNER_ESCALATED: (
        NotificationMessages.DELIVERY_NO_PARTNER_ESCALATED
    ),
    NotificationType.DELIVERY_CANCELLATION_ESCALATED: (
        NotificationMessages.DELIVERY_CANCELLATION_ESCALATED
    ),
    NotificationType.DELIVERY_CANCELLED_REFUND_DUE: (
        NotificationMessages.DELIVERY_CANCELLED_REFUND_DUE
    ),
    NotificationType.DELIVERY_FEE_REFUND_DUE: NotificationMessages.DELIVERY_FEE_REFUND_DUE,
    NotificationType.DELIVERY_SELF_PICKUP_CHOSEN: (
        NotificationMessages.DELIVERY_SELF_PICKUP_CHOSEN
    ),
    NotificationType.DELIVERY_PARTNER_AUTO_OFFLINE: (
        NotificationMessages.DELIVERY_PARTNER_AUTO_OFFLINE
    ),
    NotificationType.DELIVERY_PARTNER_SUSPENDED: NotificationMessages.DELIVERY_PARTNER_SUSPENDED,
    NotificationType.DELIVERY_PARTNER_REACTIVATED: (
        NotificationMessages.DELIVERY_PARTNER_REACTIVATED
    ),
    NotificationType.COMMUNITY_SUBMITTED: NotificationMessages.COMMUNITY_SUBMITTED,
    NotificationType.COMMUNITY_APPROVED: NotificationMessages.COMMUNITY_APPROVED,
    NotificationType.COMMUNITY_REJECTED: NotificationMessages.COMMUNITY_REJECTED,
    NotificationType.COMMUNITY_JOIN_REQUESTED: NotificationMessages.COMMUNITY_JOIN_REQUESTED,
    NotificationType.COMMUNITY_JOIN_APPROVED: NotificationMessages.COMMUNITY_JOIN_APPROVED,
    NotificationType.COMMUNITY_JOIN_REJECTED: NotificationMessages.COMMUNITY_JOIN_REJECTED,
    NotificationType.COMMUNITY_POST_REMOVED: NotificationMessages.COMMUNITY_POST_REMOVED,
    NotificationType.DEAL_ACCEPTANCE_REQUESTED: NotificationMessages.DEAL_ACCEPTANCE_REQUESTED,
    NotificationType.DEAL_NO_ELIGIBLE_ACCEPTORS: NotificationMessages.DEAL_NO_ELIGIBLE_ACCEPTORS,
    NotificationType.DEAL_NO_ELIGIBLE_ACCEPTORS_ADMIN: (
        NotificationMessages.DEAL_NO_ELIGIBLE_ACCEPTORS_ADMIN
    ),
    NotificationType.DEAL_PUBLICATION_ESCALATED: (NotificationMessages.DEAL_PUBLICATION_ESCALATED),
    NotificationType.DEAL_RETURNED_TO_DRAFT: NotificationMessages.DEAL_RETURNED_TO_DRAFT,
    NotificationType.DEAL_PARTICIPATION_REQUESTED: (
        NotificationMessages.DEAL_PARTICIPATION_REQUESTED
    ),
    NotificationType.DEAL_PARTICIPATION_ESCALATED: (
        NotificationMessages.DEAL_PARTICIPATION_ESCALATED
    ),
    NotificationType.DEAL_NO_BUSINESS_ACCEPTED: NotificationMessages.DEAL_NO_BUSINESS_ACCEPTED,
    NotificationType.DEAL_PARTICIPATION_ACCEPTED: (
        NotificationMessages.DEAL_PARTICIPATION_ACCEPTED
    ),
    NotificationType.DEAL_STOCK_RECEIVED: NotificationMessages.DEAL_STOCK_RECEIVED,
    NotificationType.DEAL_READY_TO_PUBLISH: NotificationMessages.DEAL_READY_TO_PUBLISH,
    NotificationType.DEAL_AUTO_PUBLISHED: NotificationMessages.DEAL_AUTO_PUBLISHED,
    NotificationType.DEAL_ACCEPTANCE_CANCELLED: NotificationMessages.DEAL_ACCEPTANCE_CANCELLED,
    NotificationType.DEAL_PUBLISHED: NotificationMessages.DEAL_PUBLISHED,
    NotificationType.DEAL_EXPIRED: NotificationMessages.DEAL_EXPIRED,
    NotificationType.DEAL_PROMOTED_FOR_BUSINESS: NotificationMessages.DEAL_PROMOTED_FOR_BUSINESS,
    NotificationType.DEAL_REPUBLISH_REQUESTED: NotificationMessages.DEAL_REPUBLISH_REQUESTED,
    NotificationType.DEAL_BLOCKED: NotificationMessages.DEAL_BLOCKED,
    NotificationType.PLUGIN_APPROVAL_REQUESTED: NotificationMessages.PLUGIN_APPROVAL_REQUESTED,
    NotificationType.PLUGIN_APPROVAL_APPROVED: NotificationMessages.PLUGIN_APPROVAL_APPROVED,
    NotificationType.PLUGIN_APPROVAL_REJECTED: NotificationMessages.PLUGIN_APPROVAL_REJECTED,
    NotificationType.BOOKING_REQUESTED: NotificationMessages.BOOKING_REQUESTED,
    NotificationType.BOOKING_CONFIRMED: NotificationMessages.BOOKING_CONFIRMED,
    NotificationType.BOOKING_REJECTED: NotificationMessages.BOOKING_REJECTED,
    NotificationType.BOOKING_CANCELLED: NotificationMessages.BOOKING_CANCELLED,
    NotificationType.BOOKING_COMPLETED: NotificationMessages.BOOKING_COMPLETED,
    NotificationType.BOOKING_PAID: NotificationMessages.BOOKING_PAID,
    NotificationType.BOOKING_REFUND_PENDING: NotificationMessages.BOOKING_REFUND_PENDING,
    NotificationType.BOOKING_REFUNDED: NotificationMessages.BOOKING_REFUNDED,
    NotificationType.BOOKING_REFUND_REQUESTED: NotificationMessages.BOOKING_REFUND_REQUESTED,
    NotificationType.BOOKING_REFUND_COMPLETED: NotificationMessages.BOOKING_REFUND_COMPLETED,
    NotificationType.COD_DUES_OWED: NotificationMessages.COD_DUES_OWED,
    NotificationType.ORDER_RETURNING: NotificationMessages.ORDER_RETURNING,
    NotificationType.ORDER_BACK_AT_PICKUP: NotificationMessages.ORDER_BACK_AT_PICKUP,
    NotificationType.REPRESENTED_ORDER_BACK_AT_PICKUP: (
        NotificationMessages.REPRESENTED_ORDER_BACK_AT_PICKUP
    ),
    NotificationType.ORDER_COLLECTED: NotificationMessages.ORDER_COLLECTED,
    NotificationType.ORDER_HANDED_OVER: NotificationMessages.ORDER_HANDED_OVER,
    NotificationType.RETURNED_ORDER_CANCELLED: NotificationMessages.RETURNED_ORDER_CANCELLED,
    NotificationType.RETURNED_ORDER_REFUND_DUE: NotificationMessages.RETURNED_ORDER_REFUND_DUE,
    NotificationType.DUES_STATEMENT: NotificationMessages.DUES_STATEMENT,
    NotificationType.DUES_PAID: NotificationMessages.DUES_PAID,
    NotificationType.PAYOUT_PAID: NotificationMessages.PAYOUT_PAID,
    NotificationType.PARTNER_STATEMENT_PAYOUT: NotificationMessages.PARTNER_STATEMENT_PAYOUT,
    NotificationType.PARTNER_STATEMENT_TO_PAY: NotificationMessages.PARTNER_STATEMENT_TO_PAY,
    NotificationType.DEAL_REPUBLISH_APPROVED: NotificationMessages.DEAL_REPUBLISH_APPROVED,
    NotificationType.DEAL_REPUBLISH_REJECTED: NotificationMessages.DEAL_REPUBLISH_REJECTED,
    NotificationType.DEAL_CANCELLED: NotificationMessages.DEAL_CANCELLED,
    NotificationType.DEAL_HELD: NotificationMessages.DEAL_HELD,
    NotificationType.DEAL_HOLD_RELEASED: NotificationMessages.DEAL_HOLD_RELEASED,
    NotificationType.DEAL_HELD_FOR_REVIEW: NotificationMessages.DEAL_HELD_FOR_REVIEW,
    NotificationType.DEAL_REVIEW_PUBLISHED: NotificationMessages.DEAL_REVIEW_PUBLISHED,
    NotificationType.DEAL_REVIEW_REJECTED: NotificationMessages.DEAL_REVIEW_REJECTED,
    NotificationType.DEAL_ORDER_CANCELLED: NotificationMessages.DEAL_ORDER_CANCELLED,
    NotificationType.DEAL_ORDER_REFUND_DUE: NotificationMessages.DEAL_ORDER_REFUND_DUE,
    NotificationType.DEAL_ORDER_PLACED: NotificationMessages.DEAL_ORDER_PLACED,
    NotificationType.DEAL_RESUBMITTED_BY_ADMIN: NotificationMessages.DEAL_RESUBMITTED_BY_ADMIN,
    NotificationType.RATING_REPORTED: NotificationMessages.RATING_REPORTED,
    NotificationType.RATING_REPORT_UPHELD: NotificationMessages.RATING_REPORT_UPHELD,
    NotificationType.RATING_REPORT_DISMISSED: NotificationMessages.RATING_REPORT_DISMISSED,
    NotificationType.DEAL_JOINED: NotificationMessages.DEAL_JOINED,
    NotificationType.DEAL_LEFT: NotificationMessages.DEAL_LEFT,
    NotificationType.DELIVERY_REQUESTED: NotificationMessages.DELIVERY_REQUESTED,
    NotificationType.DELIVERY_ACCEPTED: NotificationMessages.DELIVERY_ACCEPTED,
    NotificationType.ROLE_UPGRADED: NotificationMessages.ROLE_UPGRADED,
    NotificationType.ROLE_DOWNGRADED: NotificationMessages.ROLE_DOWNGRADED,
    NotificationType.DELIVERY_PICKED_UP: NotificationMessages.DELIVERY_PICKED_UP,
    NotificationType.DELIVERY_PICKUP_CONFIRMED: NotificationMessages.DELIVERY_PICKUP_CONFIRMED,
    NotificationType.DELIVERY_PARCEL_RETURNED: NotificationMessages.DELIVERY_PARCEL_RETURNED,
    NotificationType.DELIVERY_STARTED: NotificationMessages.DELIVERY_STARTED,
    NotificationType.DELIVERY_DELIVERED: NotificationMessages.DELIVERY_DELIVERED,
    NotificationType.ORDER_REPRESENTATIVE_NAMED: NotificationMessages.ORDER_REPRESENTATIVE_NAMED,
    NotificationType.DELIVERY_STARTED_WITH_REPRESENTATIVE: (
        NotificationMessages.DELIVERY_STARTED_WITH_REPRESENTATIVE
    ),
    NotificationType.REPRESENTED_DELIVERY_STARTED: (
        NotificationMessages.REPRESENTED_DELIVERY_STARTED
    ),
    NotificationType.REPRESENTED_DELIVERY_ATTEMPT_FAILED: (
        NotificationMessages.REPRESENTED_DELIVERY_ATTEMPT_FAILED
    ),
    NotificationType.REPRESENTED_DELIVERY_DELIVERED: (
        NotificationMessages.REPRESENTED_DELIVERY_DELIVERED
    ),
    NotificationType.DELIVERY_ATTEMPT_FAILED: NotificationMessages.DELIVERY_ATTEMPT_FAILED,
    NotificationType.DELIVERY_FAILED: NotificationMessages.DELIVERY_FAILED,
    NotificationType.DELIVERY_FAILED_REFUND_DUE: NotificationMessages.DELIVERY_FAILED_REFUND_DUE,
    NotificationType.DELIVERY_RETURNED: NotificationMessages.DELIVERY_RETURNED,
    NotificationType.DELIVERY_STOP_ADDED: NotificationMessages.DELIVERY_STOP_ADDED,
    NotificationType.DELIVERY_INSTANT_STOP_ADDED: NotificationMessages.DELIVERY_INSTANT_STOP_ADDED,
    NotificationType.DELIVERY_STOP_CANCELLED: NotificationMessages.DELIVERY_STOP_CANCELLED,
    NotificationType.DELIVERY_RUN_OFFERED: NotificationMessages.DELIVERY_RUN_OFFERED,
    NotificationType.DELIVERY_RUN_FINISHED_BY_ADMIN: (
        NotificationMessages.DELIVERY_RUN_FINISHED_BY_ADMIN
    ),
    NotificationType.DELIVERY_RUN_ACCEPTED: NotificationMessages.DELIVERY_RUN_ACCEPTED,
    NotificationType.DELIVERY_RUN_NOT_ACCEPTED: NotificationMessages.DELIVERY_RUN_NOT_ACCEPTED,
    NotificationType.DELIVERY_RUN_ESCALATED: NotificationMessages.DELIVERY_RUN_ESCALATED,
    NotificationType.DELIVERY_ROUTE_ASSIGNED: NotificationMessages.DELIVERY_ROUTE_ASSIGNED,
    NotificationType.DELIVERY_ROUTE_UNASSIGNED: NotificationMessages.DELIVERY_ROUTE_UNASSIGNED,
    NotificationType.DELIVERY_STOP_RESCHEDULED: NotificationMessages.DELIVERY_STOP_RESCHEDULED,
    NotificationType.DELIVERY_CASH_RECEIVED: NotificationMessages.DELIVERY_CASH_RECEIVED,
    NotificationType.DELIVERY_REJECTED: NotificationMessages.DELIVERY_REJECTED,
    NotificationType.DELIVERY_EXPIRED: NotificationMessages.DELIVERY_EXPIRED,
    NotificationType.DELIVERY_WAITING_FOR_PARTNER: (
        NotificationMessages.DELIVERY_WAITING_FOR_PARTNER
    ),
    NotificationType.LOST_FOUND_NEARBY: NotificationMessages.LOST_FOUND_NEARBY,
    NotificationType.LOST_FOUND_RESOLVED: NotificationMessages.LOST_FOUND_RESOLVED,
    NotificationType.LOST_FOUND_FOUND: NotificationMessages.LOST_FOUND_FOUND,
    NotificationType.LOST_FOUND_CLAIMED: NotificationMessages.LOST_FOUND_CLAIMED,
    NotificationType.LOST_FOUND_CLOSED: NotificationMessages.LOST_FOUND_CLOSED,
}


def _booking_refund_metadata(booking_number: str, item_name: str, amount: str) -> dict[str, Any]:
    return {
        ORDER_NUMBER_METADATA_KEY: booking_number,
        PLUGIN_ITEM_NAME_METADATA_KEY: item_name,
        AMOUNT_METADATA_KEY: amount,
    }


class NotificationService:
    def __init__(
        self,
        db: Session,
        publisher: RealtimePublisher | None = None,
        push_publisher: PushPublisher | None = None,
    ) -> None:
        self._publisher = publisher or get_realtime_publisher()
        self._push = push_publisher or get_push_publisher()
        self._notifications = NotificationRepository(db)
        self._settings = UserNotificationSettingsRepository(db)
        self._users = UserRepository(db)
        self._delivery_requests = DeliveryRequestRepository(db)

    def notify_user_followed(self, follower: User, followed_id: UUID) -> None:
        self._create_if_enabled(
            recipient_id=followed_id,
            actor_id=follower.id,
            type_=NotificationType.USER_FOLLOWED,
            entity_type="user",
            entity_id=follower.id,
            is_enabled=lambda settings: settings.followers,
        )

    def notify_follow_requested(self, requester: User, target_id: UUID) -> None:
        self._create_if_enabled(
            recipient_id=target_id,
            actor_id=requester.id,
            type_=NotificationType.FOLLOW_REQUESTED,
            entity_type="user",
            entity_id=requester.id,
            is_enabled=lambda settings: settings.followers,
        )

    def notify_follow_request_accepted(self, target: User, requester_id: UUID) -> None:
        self._create_if_enabled(
            recipient_id=requester_id,
            actor_id=target.id,
            type_=NotificationType.FOLLOW_REQUEST_ACCEPTED,
            entity_type="user",
            entity_id=target.id,
            is_enabled=lambda settings: settings.followers,
        )

    def notify_role_upgrade_requested(
        self,
        actor: User,
        request_id: UUID,
        role_name: str,
        role_slug: str,
        native_admin_id: UUID | None = None,
    ) -> list[User]:
        reviewer_permissions = [PermissionName.ROLE_UPGRADE_REQUEST_APPROVE]
        if role_slug in PROMOTER_REVIEW_ROLE_SLUGS:
            reviewer_permissions.append(PermissionName.ROLE_UPGRADE_REQUEST_REVIEW_PROMOTER)
        reviewers = self._users.list_active_with_permission(
            reviewer_permissions, frozenset({RoleSlug.SUPER_ADMIN})
        )
        if role_slug == RoleSlug.DELIVERY_PARTNER:
            known = {reviewer.id for reviewer in reviewers}
            reviewers += [
                user
                for user in self._delivery_partner_reviewers(native_admin_id)
                if user.id not in known
            ]
        for reviewer in reviewers:
            self._create_if_enabled(
                recipient_id=reviewer.id,
                actor_id=actor.id,
                type_=NotificationType.ROLE_UPGRADE_REQUESTED,
                entity_type=ROLE_UPGRADE_REQUEST_ENTITY_TYPE,
                entity_id=request_id,
                is_enabled=lambda settings: settings.system_updates,
                metadata={ROLE_NAME_METADATA_KEY: role_name},
            )
        return reviewers

    def notify_role_upgrade_approved(
        self, recipient_id: UUID, actor: User, request_id: UUID, role_name: str
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=NotificationType.ROLE_UPGRADE_APPROVED,
            entity_type=ROLE_UPGRADE_REQUEST_ENTITY_TYPE,
            entity_id=request_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={ROLE_NAME_METADATA_KEY: role_name},
        )

    def notify_role_upgraded(self, recipient_id: UUID, actor: User, role_name: str) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=NotificationType.ROLE_UPGRADED,
            entity_type=USER_ENTITY_TYPE,
            entity_id=recipient_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={ROLE_NAME_METADATA_KEY: role_name},
        )

    def notify_role_downgraded(
        self, recipient_id: UUID, actor: User, role_name: str, reason: str
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=NotificationType.ROLE_DOWNGRADED,
            entity_type=USER_ENTITY_TYPE,
            entity_id=recipient_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={ROLE_NAME_METADATA_KEY: role_name, REVIEW_NOTE_METADATA_KEY: reason},
        )

    def notify_role_upgrade_rejected(
        self, recipient_id: UUID, actor: User, request_id: UUID, role_name: str
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=NotificationType.ROLE_UPGRADE_REJECTED,
            entity_type=ROLE_UPGRADE_REQUEST_ENTITY_TYPE,
            entity_id=request_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={ROLE_NAME_METADATA_KEY: role_name},
        )

    def notify_delivery_vehicle_submitted(
        self, actor: User, vehicle_id: UUID, vehicle_name: str, native_admin_id: UUID | None
    ) -> None:
        for reviewer in self._delivery_partner_reviewers(native_admin_id):
            self._notify_delivery_vehicle(
                reviewer.id,
                actor,
                NotificationType.DELIVERY_VEHICLE_SUBMITTED,
                vehicle_id,
                {VEHICLE_NAME_METADATA_KEY: vehicle_name},
            )

    def notify_delivery_vehicle_verified(
        self, recipient_id: UUID, actor: User, vehicle_id: UUID, vehicle_name: str
    ) -> None:
        self._notify_delivery_vehicle(
            recipient_id,
            actor,
            NotificationType.DELIVERY_VEHICLE_VERIFIED,
            vehicle_id,
            {VEHICLE_NAME_METADATA_KEY: vehicle_name},
        )

    def notify_delivery_vehicle_rejected(
        self,
        recipient_id: UUID,
        actor: User,
        vehicle_id: UUID,
        vehicle_name: str,
        rejection_reason: str,
    ) -> None:
        self._notify_delivery_vehicle(
            recipient_id,
            actor,
            NotificationType.DELIVERY_VEHICLE_REJECTED,
            vehicle_id,
            {
                VEHICLE_NAME_METADATA_KEY: vehicle_name,
                REVIEW_NOTE_METADATA_KEY: rejection_reason,
            },
        )

    def notify_partner_auto_offline(self, partner_id: UUID, availability_id: UUID) -> None:
        self._create_if_enabled(
            recipient_id=partner_id,
            actor_id=None,
            type_=NotificationType.DELIVERY_PARTNER_AUTO_OFFLINE,
            entity_type=PARTNER_AVAILABILITY_ENTITY_TYPE,
            entity_id=availability_id,
            is_enabled=lambda settings: settings.delivery_alerts,
        )

    def notify_partner_suspended(self, partner_id: UUID, admin: User, reason: str) -> None:
        self._notify_partner_status(
            partner_id, admin, NotificationType.DELIVERY_PARTNER_SUSPENDED, reason
        )

    def notify_partner_reactivated(self, partner_id: UUID, admin: User, reason: str) -> None:
        self._notify_partner_status(
            partner_id, admin, NotificationType.DELIVERY_PARTNER_REACTIVATED, reason
        )

    def _notify_partner_status(
        self, partner_id: UUID, admin: User, type_: NotificationType, reason: str
    ) -> None:
        self._create_if_enabled(
            recipient_id=partner_id,
            actor_id=admin.id,
            type_=type_,
            entity_type=USER_ENTITY_TYPE,
            entity_id=partner_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={REVIEW_NOTE_METADATA_KEY: reason},
        )

    def notify_verification_submitted(
        self,
        actor: User,
        type_: NotificationType,
        entity_type: str,
        verification_id: UUID,
        native_admin_id: UUID | None,
    ) -> None:
        for reviewer in self._village_reviewers(
            PermissionName.SELLER_VERIFICATION_REVIEW, native_admin_id
        ):
            self._create_if_enabled(
                recipient_id=reviewer.id,
                actor_id=actor.id,
                type_=type_,
                entity_type=entity_type,
                entity_id=verification_id,
                is_enabled=lambda settings: settings.system_updates,
            )

    def notify_verification_decided(
        self,
        recipient_id: UUID,
        reviewer: User,
        type_: NotificationType,
        entity_type: str,
        verification_id: UUID,
        review_note: str | None = None,
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=reviewer.id,
            type_=type_,
            entity_type=entity_type,
            entity_id=verification_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={REVIEW_NOTE_METADATA_KEY: review_note} if review_note else None,
        )

    def _delivery_partner_reviewers(self, native_admin_id: UUID | None) -> list[User]:
        return self._village_reviewers(PermissionName.DELIVERY_PARTNER_REVIEW, native_admin_id)

    def _village_reviewers(self, permission: str, native_admin_id: UUID | None) -> list[User]:
        candidates = self._users.list_active_with_permission(
            [permission], frozenset({RoleSlug.SUPER_ADMIN})
        )
        return [user for user in candidates if is_super_admin(user) or user.id == native_admin_id]

    def _notify_delivery_vehicle(
        self,
        recipient_id: UUID,
        actor: User,
        type_: NotificationType,
        vehicle_id: UUID,
        metadata: dict[str, Any],
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=type_,
            entity_type=DELIVERY_VEHICLE_ENTITY_TYPE,
            entity_id=vehicle_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def notify_category_suggested(
        self, actor: User, category_id: UUID, category_name: str
    ) -> list[User]:
        reviewers = self._users.list_active_with_permission(
            [PermissionName.CATEGORY_APPROVE], frozenset({RoleSlug.SUPER_ADMIN})
        )
        for reviewer in reviewers:
            self._create_if_enabled(
                recipient_id=reviewer.id,
                actor_id=actor.id,
                type_=NotificationType.CATEGORY_SUGGESTED,
                entity_type=CATEGORY_ENTITY_TYPE,
                entity_id=category_id,
                is_enabled=lambda settings: settings.system_updates,
                metadata={CATEGORY_NAME_METADATA_KEY: category_name},
            )
        return reviewers

    def notify_category_approved(
        self, recipient_id: UUID, actor: User, category_id: UUID, category_name: str
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=NotificationType.CATEGORY_APPROVED,
            entity_type=CATEGORY_ENTITY_TYPE,
            entity_id=category_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={CATEGORY_NAME_METADATA_KEY: category_name},
        )

    def notify_category_rejected(
        self,
        recipient_id: UUID,
        actor: User,
        category_id: UUID,
        category_name: str,
        review_note: str,
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=NotificationType.CATEGORY_REJECTED,
            entity_type=CATEGORY_ENTITY_TYPE,
            entity_id=category_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={
                CATEGORY_NAME_METADATA_KEY: category_name,
                REVIEW_NOTE_METADATA_KEY: review_note,
            },
        )

    def notify_business_submitted(
        self,
        actor: User,
        business_id: UUID,
        business_name: str,
        native_admin_id: UUID | None,
    ) -> list[User]:
        candidates = self._users.list_active_with_permission(
            [PermissionName.BUSINESS_REVIEW], frozenset({RoleSlug.SUPER_ADMIN})
        )
        reviewers = [
            user for user in candidates if is_super_admin(user) or user.id == native_admin_id
        ]
        for reviewer in reviewers:
            self._create_if_enabled(
                recipient_id=reviewer.id,
                actor_id=actor.id,
                type_=NotificationType.BUSINESS_SUBMITTED,
                entity_type=BUSINESS_ENTITY_TYPE,
                entity_id=business_id,
                is_enabled=lambda settings: settings.system_updates,
                metadata={BUSINESS_NAME_METADATA_KEY: business_name},
            )
        return reviewers

    def notify_business_approved(
        self, recipient_id: UUID, actor: User, business_id: UUID, business_name: str
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=NotificationType.BUSINESS_APPROVED,
            entity_type=BUSINESS_ENTITY_TYPE,
            entity_id=business_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={BUSINESS_NAME_METADATA_KEY: business_name},
        )

    def notify_business_rejected(
        self,
        recipient_id: UUID,
        actor: User,
        business_id: UUID,
        business_name: str,
        review_note: str,
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=NotificationType.BUSINESS_REJECTED,
            entity_type=BUSINESS_ENTITY_TYPE,
            entity_id=business_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={
                BUSINESS_NAME_METADATA_KEY: business_name,
                REVIEW_NOTE_METADATA_KEY: review_note,
            },
        )

    def notify_business_location_required(
        self, recipient_id: UUID, business_id: UUID, business_name: str
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=None,
            type_=NotificationType.BUSINESS_LOCATION_REQUIRED,
            entity_type=BUSINESS_ENTITY_TYPE,
            entity_id=business_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={BUSINESS_NAME_METADATA_KEY: business_name},
        )

    def notify_community_submitted(
        self, actor: User, community_id: UUID, community_name: str
    ) -> list[User]:
        reviewers = self._users.list_active_with_permission(
            [PermissionName.COMMUNITY_APPROVE], frozenset({RoleSlug.SUPER_ADMIN})
        )
        for reviewer in reviewers:
            self._notify_community(
                reviewer.id,
                actor,
                NotificationType.COMMUNITY_SUBMITTED,
                community_id,
                community_name,
            )
        return reviewers

    def notify_community_reviewed(
        self,
        recipient_id: UUID,
        actor: User,
        community_id: UUID,
        community_name: str,
        review_note: str | None,
    ) -> None:
        type_ = (
            NotificationType.COMMUNITY_REJECTED
            if review_note is not None
            else NotificationType.COMMUNITY_APPROVED
        )
        self._notify_community(
            recipient_id, actor, type_, community_id, community_name, review_note
        )

    def notify_community_join_requested(
        self, owner_id: UUID, actor: User, community_id: UUID, community_name: str
    ) -> None:
        self._notify_community(
            owner_id,
            actor,
            NotificationType.COMMUNITY_JOIN_REQUESTED,
            community_id,
            community_name,
        )

    def notify_community_join_decided(
        self,
        recipient_id: UUID,
        actor: User,
        community_id: UUID,
        community_name: str,
        approved: bool,
    ) -> None:
        type_ = (
            NotificationType.COMMUNITY_JOIN_APPROVED
            if approved
            else NotificationType.COMMUNITY_JOIN_REJECTED
        )
        self._notify_community(recipient_id, actor, type_, community_id, community_name)

    def notify_community_post_removed(
        self, recipient_id: UUID, actor: User, community_id: UUID, community_name: str, reason: str
    ) -> None:
        self._notify_community(
            recipient_id,
            actor,
            NotificationType.COMMUNITY_POST_REMOVED,
            community_id,
            community_name,
            reason,
        )

    def _notify_community(
        self,
        recipient_id: UUID,
        actor: User,
        type_: NotificationType,
        community_id: UUID,
        community_name: str,
        review_note: str | None = None,
    ) -> None:
        metadata: dict[str, Any] = {COMMUNITY_NAME_METADATA_KEY: community_name}
        if review_note is not None:
            metadata[REVIEW_NOTE_METADATA_KEY] = review_note
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=type_,
            entity_type=COMMUNITY_ENTITY_TYPE,
            entity_id=community_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def notify_deal_acceptance_requested(
        self, recipient_id: UUID, actor: User, deal_id: UUID, deal_name: str
    ) -> None:
        self._notify_deal(
            recipient_id, actor.id, NotificationType.DEAL_ACCEPTANCE_REQUESTED, deal_id, deal_name
        )

    def notify_deal_publication_escalated(
        self, native_admin_id: UUID | None, deal_id: UUID, deal_name: str
    ) -> None:
        for admin in self._escalation_recipients(native_admin_id):
            self._notify_deal(
                admin.id, None, NotificationType.DEAL_PUBLICATION_ESCALATED, deal_id, deal_name
            )

    def notify_deal_participation_escalated(
        self, native_admin_id: UUID | None, deal_id: UUID, deal_name: str
    ) -> None:
        for admin in self._escalation_recipients(native_admin_id):
            self._notify_deal(
                admin.id, None, NotificationType.DEAL_PARTICIPATION_ESCALATED, deal_id, deal_name
            )

    def notify_delivery_escalated(
        self,
        native_admin_id: UUID | None,
        type_: NotificationType,
        request_id: UUID,
        order_number: str,
    ) -> None:
        for admin in self._escalation_recipients(native_admin_id):
            self.notify_delivery(admin.id, None, type_, request_id, order_number)

    def notify_route_run_escalated(
        self, native_admin_id: UUID | None, route_id: UUID, route_name: str
    ) -> None:
        for admin in self._escalation_recipients(native_admin_id):
            self.notify_route_courier_change(
                admin.id, None, NotificationType.DELIVERY_RUN_ESCALATED, route_id, route_name
            )

    def notify_rating_reported(self, native_admin_id: UUID | None, report_id: UUID) -> None:
        for admin in self._escalation_recipients(native_admin_id):
            self._create_if_enabled(
                recipient_id=admin.id,
                actor_id=None,
                type_=NotificationType.RATING_REPORTED,
                entity_type=RATING_REPORT_ENTITY_TYPE,
                entity_id=report_id,
                is_enabled=lambda settings: settings.system_updates,
            )

    def notify_rating_report_resolved(
        self,
        reporter_id: UUID,
        actor_id: UUID,
        rating_id: UUID,
        *,
        upheld: bool,
        note: str | None,
    ) -> None:
        self._create_if_enabled(
            recipient_id=reporter_id,
            actor_id=actor_id,
            type_=(
                NotificationType.RATING_REPORT_UPHELD
                if upheld
                else NotificationType.RATING_REPORT_DISMISSED
            ),
            entity_type=RATING_ENTITY_TYPE,
            entity_id=rating_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={RESPONSE_NOTE_METADATA_KEY: note} if note else None,
        )

    def _escalation_recipients(self, native_admin_id: UUID | None) -> list[User]:
        admins = self._users.list_active_with_permission([], ADMIN_ROLE_SLUGS)
        village_admins = [admin for admin in admins if admin.id == native_admin_id]
        return village_admins or [admin for admin in admins if is_super_admin(admin)]

    def notify_deal_returned_to_draft(
        self, creator_id: UUID, deal_id: UUID, deal_name: str
    ) -> None:
        self._notify_deal(
            creator_id, None, NotificationType.DEAL_RETURNED_TO_DRAFT, deal_id, deal_name
        )

    def notify_deal_acceptance_cancelled(
        self, user_id: UUID, deal_id: UUID, deal_name: str
    ) -> None:
        self._notify_deal(
            user_id, None, NotificationType.DEAL_ACCEPTANCE_CANCELLED, deal_id, deal_name
        )

    def notify_no_business_accepted(self, creator_id: UUID, deal_id: UUID, deal_name: str) -> None:
        self._notify_deal(
            creator_id, None, NotificationType.DEAL_NO_BUSINESS_ACCEPTED, deal_id, deal_name
        )

    def notify_deal_published(
        self, creator_id: UUID, actor: User, deal_id: UUID, deal_name: str
    ) -> None:
        self._notify_deal(creator_id, actor.id, NotificationType.DEAL_PUBLISHED, deal_id, deal_name)

    def notify_deal_event(
        self,
        recipient_id: UUID,
        actor: User,
        type_: NotificationType,
        deal_id: UUID,
        deal_name: str,
        note: str | None = None,
    ) -> None:
        self._notify_deal(recipient_id, actor.id, type_, deal_id, deal_name, note)

    def notify_held_deal_reviewers(self, actor: User, deal_id: UUID, deal_name: str) -> None:
        reviewers = self._users.list_active_with_permission(
            [PermissionName.DEAL_REVIEW_HELD], frozenset({RoleSlug.SUPER_ADMIN})
        )
        for reviewer in reviewers:
            self._notify_deal(
                reviewer.id, actor.id, NotificationType.DEAL_HELD_FOR_REVIEW, deal_id, deal_name
            )

    def notify_deal_order_cancelled(
        self,
        recipient_id: UUID,
        actor: User,
        order_id: UUID,
        order_number: str,
        deal_name: str,
        refund_amount: str | None,
    ) -> None:
        metadata: dict[str, Any] = {
            DEAL_NAME_METADATA_KEY: deal_name,
            ORDER_NUMBER_METADATA_KEY: order_number,
        }
        type_ = NotificationType.DEAL_ORDER_CANCELLED
        if refund_amount is not None:
            metadata[AMOUNT_METADATA_KEY] = refund_amount
            type_ = NotificationType.DEAL_ORDER_REFUND_DUE
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=type_,
            entity_type=ORDER_ENTITY_TYPE,
            entity_id=order_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def notify_deal_order_placed(
        self,
        seller_id: UUID,
        customer_id: UUID,
        order_id: UUID,
        order_number: str,
        deal_name: str,
    ) -> None:
        self._create_if_enabled(
            recipient_id=seller_id,
            actor_id=customer_id,
            type_=NotificationType.DEAL_ORDER_PLACED,
            entity_type=ORDER_ENTITY_TYPE,
            entity_id=order_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={DEAL_NAME_METADATA_KEY: deal_name, ORDER_NUMBER_METADATA_KEY: order_number},
        )

    def notify_deal_expired(self, creator_id: UUID, deal_id: UUID, deal_name: str) -> None:
        self._notify_deal(creator_id, None, NotificationType.DEAL_EXPIRED, deal_id, deal_name)

    def _notify_deal(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        deal_id: UUID,
        deal_name: str,
        note: str | None = None,
    ) -> None:
        metadata: dict[str, Any] = {DEAL_NAME_METADATA_KEY: deal_name}
        if note:
            metadata[RESPONSE_NOTE_METADATA_KEY] = note
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor_id,
            type_=type_,
            entity_type=DEAL_ENTITY_TYPE,
            entity_id=deal_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def notify_plugin_approval(
        self,
        recipient_id: UUID,
        actor: User,
        type_: NotificationType,
        entity_type: str,
        entity_id: UUID,
        item_name: str,
        review_note: str | None = None,
    ) -> None:
        metadata: dict[str, Any] = {PLUGIN_ITEM_NAME_METADATA_KEY: item_name}
        if review_note:
            metadata[RESPONSE_NOTE_METADATA_KEY] = review_note
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=type_,
            entity_type=entity_type,
            entity_id=entity_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def notify_booking(
        self,
        recipient_id: UUID,
        actor: User,
        type_: NotificationType,
        booking_id: UUID,
        booking_number: str,
        item_name: str,
        note: str | None = None,
    ) -> None:
        metadata: dict[str, Any] = {
            ORDER_NUMBER_METADATA_KEY: booking_number,
            PLUGIN_ITEM_NAME_METADATA_KEY: item_name,
        }
        if note:
            metadata[RESPONSE_NOTE_METADATA_KEY] = note
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=type_,
            entity_type=BOOKING_ENTITY_TYPE,
            entity_id=booking_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def notify_booking_refund(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        booking_id: UUID,
        booking_number: str,
        item_name: str,
        amount: str,
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor_id,
            type_=type_,
            entity_type=BOOKING_ENTITY_TYPE,
            entity_id=booking_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=_booking_refund_metadata(booking_number, item_name, amount),
        )

    def notify_booking_refund_reviewers(
        self,
        actor_id: UUID | None,
        refund_id: UUID,
        booking_number: str,
        item_name: str,
        amount: str,
    ) -> None:
        reviewers = self._users.list_active_with_permission(
            [PermissionName.BOOKING_REFUND_MANAGE], frozenset({RoleSlug.SUPER_ADMIN})
        )
        for reviewer in reviewers:
            self._create_if_enabled(
                recipient_id=reviewer.id,
                actor_id=actor_id,
                type_=NotificationType.BOOKING_REFUND_REQUESTED,
                entity_type=BOOKING_REFUND_ENTITY_TYPE,
                entity_id=refund_id,
                is_enabled=lambda settings: settings.system_updates,
                metadata=_booking_refund_metadata(booking_number, item_name, amount),
            )

    def notify_finance(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        entity_type: str,
        entity_id: UUID,
        amount: str,
        reference: str = "",
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor_id,
            type_=type_,
            entity_type=entity_type,
            entity_id=entity_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={AMOUNT_METADATA_KEY: amount, ORDER_NUMBER_METADATA_KEY: reference},
        )

    def notify_partner_statement(
        self, recipient_id: UUID, type_: NotificationType, earnings: str, dues: str, amount: str
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=None,
            type_=type_,
            entity_type=PARTNER_STATEMENT_ENTITY_TYPE,
            entity_id=recipient_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={
                EARNINGS_METADATA_KEY: earnings,
                DUES_METADATA_KEY: dues,
                AMOUNT_METADATA_KEY: amount,
            },
        )

    def notify_delivery(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        request_id: UUID,
        order_number: str,
        handover_otp: str | None = None,
        delivery_date: str | None = None,
        amount: str | None = None,
    ) -> None:
        metadata = {ORDER_NUMBER_METADATA_KEY: order_number}
        if handover_otp is not None:
            metadata[HANDOVER_OTP_METADATA_KEY] = handover_otp
        if delivery_date is not None:
            metadata[DELIVERY_DATE_METADATA_KEY] = delivery_date
        if amount is not None:
            metadata[AMOUNT_METADATA_KEY] = amount
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor_id,
            type_=type_,
            entity_type=DELIVERY_ENTITY_TYPE,
            entity_id=request_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def notify_represented_order(
        self,
        representative_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        order_id: UUID,
        order_number: str,
        handover_otp: str | None = None,
        delivery_date: str | None = None,
    ) -> None:
        metadata = {ORDER_NUMBER_METADATA_KEY: order_number}
        if handover_otp is not None:
            metadata[HANDOVER_OTP_METADATA_KEY] = handover_otp
        if delivery_date is not None:
            metadata[DELIVERY_DATE_METADATA_KEY] = delivery_date
        self._create_if_enabled(
            recipient_id=representative_id,
            actor_id=actor_id,
            type_=type_,
            entity_type=ORDER_ENTITY_TYPE,
            entity_id=order_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def notify_order(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        order_id: UUID,
        order_number: str,
        amount: str | None = None,
    ) -> None:
        metadata = {ORDER_NUMBER_METADATA_KEY: order_number}
        if amount is not None:
            metadata[AMOUNT_METADATA_KEY] = amount
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor_id,
            type_=type_,
            entity_type=ORDER_ENTITY_TYPE,
            entity_id=order_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def represented_order_notified_since(
        self, representative_id: UUID, type_: NotificationType, order_id: UUID, since: datetime
    ) -> bool:
        return self._notifications.exists_for_entity_since(
            representative_id, type_, order_id, since
        )

    def notify_delivery_alert(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        request_id: UUID,
        order_number: str,
        route_name: str | None = None,
        delivery_date: str | None = None,
    ) -> None:
        metadata: dict[str, Any] = {ORDER_NUMBER_METADATA_KEY: order_number}
        if route_name is not None:
            metadata[ROUTE_NAME_METADATA_KEY] = route_name
        if delivery_date is not None:
            metadata[DELIVERY_DATE_METADATA_KEY] = delivery_date
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor_id,
            type_=type_,
            entity_type=DELIVERY_ENTITY_TYPE,
            entity_id=request_id,
            is_enabled=lambda settings: settings.delivery_alerts,
            metadata=metadata,
        )

    def notify_route_courier_change(
        self,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        route_id: UUID,
        route_name: str,
        stop_count: int | None = None,
    ) -> None:
        metadata: dict[str, Any] = {ROUTE_NAME_METADATA_KEY: route_name}
        if stop_count is not None:
            metadata[STOP_COUNT_METADATA_KEY] = stop_count
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor_id,
            type_=type_,
            entity_type=DELIVERY_ROUTE_ENTITY_TYPE,
            entity_id=route_id,
            is_enabled=lambda settings: settings.delivery_alerts,
            metadata=metadata,
        )

    def notify_cash_received(
        self,
        recipient_id: UUID,
        actor_id: UUID,
        handover_id: UUID,
        amount: str,
        collection_count: int,
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor_id,
            type_=NotificationType.DELIVERY_CASH_RECEIVED,
            entity_type=DELIVERY_CASH_HANDOVER_ENTITY_TYPE,
            entity_id=handover_id,
            is_enabled=lambda settings: settings.delivery_alerts,
            metadata={
                AMOUNT_METADATA_KEY: amount,
                COLLECTION_COUNT_METADATA_KEY: collection_count,
            },
        )

    def delivery_notified_since(
        self, recipient_id: UUID, type_: NotificationType, request_id: UUID, since: datetime
    ) -> bool:
        return self._notifications.exists_for_entity_since(recipient_id, type_, request_id, since)

    def notify_lost_found_nearby(
        self, recipient_id: UUID, actor: User, item_id: UUID, item_title: str, item_kind: str
    ) -> None:
        self._notify_lost_found(
            recipient_id, actor, NotificationType.LOST_FOUND_NEARBY, item_id, item_title, item_kind
        )

    def notify_lost_found_resolved(
        self, recipient_id: UUID, actor: User, item_id: UUID, item_title: str, item_kind: str
    ) -> None:
        self._notify_lost_found(
            recipient_id,
            actor,
            NotificationType.LOST_FOUND_RESOLVED,
            item_id,
            item_title,
            item_kind,
        )

    def notify_lost_found_closed(
        self, actor: User, owner_id: UUID, item_id: UUID, item_title: str, item_kind: str
    ) -> None:
        informed = set(
            self._notifications.list_recipient_ids_for_entity(
                item_id, [NotificationType.LOST_FOUND_NEARBY]
            )
        )
        responders = set(
            self._notifications.list_actor_ids_for_entity(item_id, LOST_FOUND_RESPONSE_TYPES)
        )
        for recipient_id in (informed | responders) - {actor.id, owner_id}:
            self._notify_lost_found(
                recipient_id,
                actor,
                NotificationType.LOST_FOUND_CLOSED,
                item_id,
                item_title,
                item_kind,
            )

    def has_lost_found_response(self, recipient_id: UUID, actor: User, item_id: UUID) -> bool:
        return self._notifications.exists_from_actor(
            recipient_id, actor.id, item_id, LOST_FOUND_RESPONSE_TYPES
        )

    def notify_lost_found_response(
        self,
        recipient_id: UUID,
        actor: User,
        item_id: UUID,
        item_title: str,
        item_kind: str,
        note: str | None,
    ) -> None:
        type_ = (
            NotificationType.LOST_FOUND_FOUND
            if item_kind == LOST_ITEM_KIND
            else NotificationType.LOST_FOUND_CLAIMED
        )
        metadata = {ITEM_TITLE_METADATA_KEY: item_title, ITEM_KIND_METADATA_KEY: item_kind}
        if note:
            metadata[RESPONSE_NOTE_METADATA_KEY] = note
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=type_,
            entity_type=LOST_FOUND_ENTITY_TYPE,
            entity_id=item_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata=metadata,
        )

    def _notify_lost_found(
        self,
        recipient_id: UUID,
        actor: User,
        type_: NotificationType,
        item_id: UUID,
        item_title: str,
        item_kind: str,
    ) -> None:
        self._create_if_enabled(
            recipient_id=recipient_id,
            actor_id=actor.id,
            type_=type_,
            entity_type=LOST_FOUND_ENTITY_TYPE,
            entity_id=item_id,
            is_enabled=lambda settings: settings.system_updates,
            metadata={ITEM_TITLE_METADATA_KEY: item_title, ITEM_KIND_METADATA_KEY: item_kind},
        )

    def notify_post_liked(self, post: Post, actor: User) -> None:
        self._create_if_enabled(
            recipient_id=post.user_id,
            actor_id=actor.id,
            type_=NotificationType.POST_LIKED,
            entity_type="post",
            entity_id=post.id,
            is_enabled=lambda settings: settings.likes,
        )

    def notify_post_commented(self, post: Post, actor: User, comment_id: UUID) -> None:
        self._create_if_enabled(
            recipient_id=post.user_id,
            actor_id=actor.id,
            type_=NotificationType.POST_COMMENTED,
            entity_type="post",
            entity_id=post.id,
            is_enabled=lambda settings: settings.comments,
            metadata={"comment_id": str(comment_id)},
        )

    def notify_comment_liked(self, comment: PostComment, actor: User) -> None:
        self._create_if_enabled(
            recipient_id=comment.user_id,
            actor_id=actor.id,
            type_=NotificationType.COMMENT_LIKED,
            entity_type="post",
            entity_id=comment.post_id,
            is_enabled=lambda settings: settings.likes,
            metadata={"comment_id": str(comment.id)},
        )

    def list_notifications(
        self, recipient: User, params: PaginationParams, unread_only: bool
    ) -> tuple[list[NotificationRead], int]:
        notifications, total = self._notifications.list_for_recipient(
            recipient.id, params, unread_only
        )
        order_ids = self._order_ids(notifications)
        return [self._to_read(notification, order_ids) for notification in notifications], total

    def get_unread_count(self, recipient: User) -> int:
        return self._notifications.count_unread(recipient.id)

    def mark_notification_read(self, recipient: User, notification_id: UUID) -> NotificationRead:
        notification = self._get_owned(notification_id, recipient.id)
        was_unread = not notification.is_read
        updated = self._notifications.mark_read(notification)
        if was_unread:
            self._publish_read(recipient.id, {"notification_id": str(updated.id), "is_read": True})
        return self._to_read(updated)

    def mark_all_notifications_read(self, recipient: User) -> None:
        marked_count = self._notifications.mark_all_read(recipient.id)
        if marked_count:
            self._publish_read(recipient.id, {"all_read": True})

    def _get_owned(self, notification_id: UUID, recipient_id: UUID) -> Notification:
        notification = self._notifications.get_by_id_for_recipient(notification_id, recipient_id)
        if notification is None:
            raise NotFoundError(NotificationMessages.NOT_FOUND)
        return notification

    def _create_if_enabled(
        self,
        *,
        recipient_id: UUID,
        actor_id: UUID | None,
        type_: NotificationType,
        entity_type: str,
        entity_id: UUID,
        is_enabled: Callable[[UserNotificationSettings], bool],
        metadata: dict[str, Any] | None = None,
    ) -> None:
        if actor_id is not None and recipient_id == actor_id:
            return
        settings = self._get_or_create_settings(recipient_id)
        if not is_enabled(settings):
            return
        notification = self._notifications.add(
            Notification(
                recipient_id=recipient_id,
                actor_id=actor_id,
                type=type_,
                entity_type=entity_type,
                entity_id=entity_id,
                metadata_=metadata,
            )
        )
        self._publish_created(notification)
        if settings.push_enabled:
            self._push_created(notification)

    def _push_created(self, notification: Notification) -> None:
        if not self._push.enabled:
            return
        try:
            read = self._to_read(notification)
            self._push.publish(
                PushMessage(
                    user_id=notification.recipient_id,
                    title=NotificationMessages.PUSH_TITLE,
                    body=read.message,
                    data={
                        PUSH_NOTIFICATION_ID_KEY: str(read.id),
                        PUSH_TYPE_KEY: read.type.value,
                        PUSH_ENTITY_TYPE_KEY: read.entity_type or "",
                        PUSH_ENTITY_ID_KEY: str(read.entity_id) if read.entity_id else "",
                    },
                )
            )
        except Exception:
            logger.exception("Failed to queue push for user %s", notification.recipient_id)

    def _publish_created(self, notification: Notification) -> None:
        self._publish_if_connected(
            notification.recipient_id,
            lambda: RealtimeEvent(
                type=RealtimeEventType.NOTIFICATION_CREATED,
                data={
                    "notification": self._to_read(notification).model_dump(mode="json"),
                    "unread_count": self._notifications.count_unread(notification.recipient_id),
                },
            ),
        )

    def _publish_read(self, recipient_id: UUID, change: dict[str, Any]) -> None:
        self._publish_if_connected(
            recipient_id,
            lambda: RealtimeEvent(
                type=RealtimeEventType.NOTIFICATION_READ,
                data={**change, "unread_count": self._notifications.count_unread(recipient_id)},
            ),
        )

    def _publish_if_connected(
        self, recipient_id: UUID, build_event: Callable[[], RealtimeEvent]
    ) -> None:
        try:
            if self._publisher.has_connections(recipient_id):
                self._publisher.publish_to_user(recipient_id, build_event())
        except Exception:
            logger.exception("Failed to publish realtime event to user %s", recipient_id)

    def _get_or_create_settings(self, user_id: UUID) -> UserNotificationSettings:
        settings = self._settings.get_by_user_id(user_id)
        if settings is not None:
            return settings
        return self._settings.add(UserNotificationSettings(user_id=user_id))

    def _order_ids(self, notifications: list[Notification]) -> dict[UUID, UUID]:
        request_ids = {
            notification.entity_id
            for notification in notifications
            if notification.entity_type == DELIVERY_ENTITY_TYPE and notification.entity_id
        }
        return self._delivery_requests.order_ids_for(request_ids) if request_ids else {}

    def _order_id_of(self, notification: Notification, order_ids: dict[UUID, UUID]) -> UUID | None:
        if notification.entity_type == ORDER_ENTITY_TYPE:
            return notification.entity_id
        if notification.entity_id is None:
            return None
        return order_ids.get(notification.entity_id)

    def _to_read(
        self, notification: Notification, order_ids: dict[UUID, UUID] | None = None
    ) -> NotificationRead:
        known = order_ids if order_ids is not None else self._order_ids([notification])
        return NotificationRead(
            id=notification.id,
            type=notification.type,
            message=self._render_message(notification),
            entity_type=notification.entity_type,
            entity_id=notification.entity_id,
            order_id=self._order_id_of(notification, known),
            is_read=notification.is_read,
            created_at=notification.created_at,
        )

    def _render_message(self, notification: Notification) -> str:
        metadata = notification.metadata_ or {}
        message = NOTIFICATION_MESSAGE_TEMPLATES[notification.type].format(
            actor=self._actor_name(notification.actor_id),
            role_name=metadata.get(ROLE_NAME_METADATA_KEY, ""),
            category_name=metadata.get(CATEGORY_NAME_METADATA_KEY, ""),
            community_name=metadata.get(COMMUNITY_NAME_METADATA_KEY, ""),
            review_note=metadata.get(REVIEW_NOTE_METADATA_KEY, ""),
            business_name=metadata.get(BUSINESS_NAME_METADATA_KEY, ""),
            vehicle_name=metadata.get(VEHICLE_NAME_METADATA_KEY, ""),
            deal_name=metadata.get(DEAL_NAME_METADATA_KEY, ""),
            plugin_item_name=metadata.get(PLUGIN_ITEM_NAME_METADATA_KEY, ""),
            order_number=metadata.get(ORDER_NUMBER_METADATA_KEY, ""),
            handover_otp=metadata.get(HANDOVER_OTP_METADATA_KEY, ""),
            item_title=metadata.get(ITEM_TITLE_METADATA_KEY, ""),
            item_kind=metadata.get(ITEM_KIND_METADATA_KEY, ""),
            amount=metadata.get(AMOUNT_METADATA_KEY, ""),
            earnings=metadata.get(EARNINGS_METADATA_KEY, ""),
            dues=metadata.get(DUES_METADATA_KEY, ""),
            delivery_date=metadata.get(DELIVERY_DATE_METADATA_KEY, ""),
            route_name=metadata.get(ROUTE_NAME_METADATA_KEY, ""),
            stop_count=metadata.get(STOP_COUNT_METADATA_KEY, ""),
            collection_count=metadata.get(COLLECTION_COUNT_METADATA_KEY, ""),
        )
        note = metadata.get(RESPONSE_NOTE_METADATA_KEY)
        if note:
            message += NotificationMessages.RESPONSE_NOTE_SUFFIX.format(response_note=note)
        return message

    def _actor_name(self, actor_id: UUID | None) -> str:
        if actor_id is None:
            return NotificationMessages.UNKNOWN_ACTOR
        actor = self._users.get_by_id_including_deleted(actor_id)
        if actor is None:
            return NotificationMessages.UNKNOWN_ACTOR
        return f"{actor.first_name} {actor.last_name}"
