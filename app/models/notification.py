import enum
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Boolean, Enum, ForeignKey, Index, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin


class NotificationType(enum.StrEnum):
    USER_FOLLOWED = "user_followed"
    FOLLOW_REQUESTED = "follow_requested"
    FOLLOW_REQUEST_ACCEPTED = "follow_request_accepted"
    POST_LIKED = "post_liked"
    POST_COMMENTED = "post_commented"
    COMMENT_LIKED = "comment_liked"
    ROLE_UPGRADE_REQUESTED = "role_upgrade_requested"
    ROLE_UPGRADE_APPROVED = "role_upgrade_approved"
    ROLE_UPGRADE_REJECTED = "role_upgrade_rejected"
    ROLE_UPGRADED = "role_upgraded"
    ROLE_DOWNGRADED = "role_downgraded"
    CATEGORY_SUGGESTED = "category_suggested"
    CATEGORY_APPROVED = "category_approved"
    CATEGORY_REJECTED = "category_rejected"
    COMMUNITY_SUBMITTED = "community_submitted"
    COMMUNITY_APPROVED = "community_approved"
    COMMUNITY_REJECTED = "community_rejected"
    COMMUNITY_JOIN_REQUESTED = "community_join_requested"
    COMMUNITY_JOIN_APPROVED = "community_join_approved"
    COMMUNITY_JOIN_REJECTED = "community_join_rejected"
    COMMUNITY_POST_REMOVED = "community_post_removed"
    DEAL_ACCEPTANCE_REQUESTED = "deal_acceptance_requested"
    DEAL_NO_ELIGIBLE_ACCEPTORS = "deal_no_eligible_acceptors"
    DEAL_NO_ELIGIBLE_ACCEPTORS_ADMIN = "deal_no_eligible_acceptors_admin"
    DEAL_PUBLICATION_ESCALATED = "deal_publication_escalated"
    DEAL_RETURNED_TO_DRAFT = "deal_returned_to_draft"
    DEAL_PARTICIPATION_REQUESTED = "deal_participation_requested"
    DEAL_PARTICIPATION_ESCALATED = "deal_participation_escalated"
    DEAL_NO_BUSINESS_ACCEPTED = "deal_no_business_accepted"
    DEAL_PARTICIPATION_ACCEPTED = "deal_participation_accepted"
    DEAL_STOCK_RECEIVED = "deal_stock_received"
    DEAL_READY_TO_PUBLISH = "deal_ready_to_publish"
    DEAL_AUTO_PUBLISHED = "deal_auto_published"
    DEAL_ACCEPTANCE_CANCELLED = "deal_acceptance_cancelled"
    DEAL_PUBLISHED = "deal_published"
    DEAL_EXPIRED = "deal_expired"
    DEAL_PROMOTED_FOR_BUSINESS = "deal_promoted_for_business"
    DEAL_REPUBLISH_REQUESTED = "deal_republish_requested"
    DEAL_BLOCKED = "deal_blocked"
    DEAL_REPUBLISH_APPROVED = "deal_republish_approved"
    DEAL_REPUBLISH_REJECTED = "deal_republish_rejected"
    DEAL_CANCELLED = "deal_cancelled"
    DEAL_HELD = "deal_held"
    DEAL_HOLD_RELEASED = "deal_hold_released"
    DEAL_HELD_FOR_REVIEW = "deal_held_for_review"
    DEAL_REVIEW_PUBLISHED = "deal_review_published"
    DEAL_REVIEW_REJECTED = "deal_review_rejected"
    DEAL_ORDER_CANCELLED = "deal_order_cancelled"
    DEAL_ORDER_REFUND_DUE = "deal_order_refund_due"
    DEAL_ORDER_PLACED = "deal_order_placed"
    DEAL_RESUBMITTED_BY_ADMIN = "deal_resubmitted_by_admin"
    RATING_REPORTED = "rating_reported"
    RATING_REPORT_UPHELD = "rating_report_upheld"
    RATING_REPORT_DISMISSED = "rating_report_dismissed"
    DEAL_JOINED = "deal_joined"
    DEAL_LEFT = "deal_left"
    ORDER_REPRESENTATIVE_NAMED = "order_representative_named"
    BUSINESS_SUBMITTED = "business_submitted"
    BUSINESS_APPROVED = "business_approved"
    BUSINESS_REJECTED = "business_rejected"
    BUSINESS_LOCATION_REQUIRED = "business_location_required"
    DELIVERY_VEHICLE_SUBMITTED = "delivery_vehicle_submitted"
    DELIVERY_VEHICLE_VERIFIED = "delivery_vehicle_verified"
    DELIVERY_VEHICLE_REJECTED = "delivery_vehicle_rejected"
    SELLER_VERIFICATION_SUBMITTED = "seller_verification_submitted"
    SELLER_VERIFICATION_APPROVED = "seller_verification_approved"
    SELLER_VERIFICATION_NEEDS_CHANGE = "seller_verification_needs_change"
    FARM_VERIFICATION_SUBMITTED = "farm_verification_submitted"
    FARM_VERIFICATION_APPROVED = "farm_verification_approved"
    FARM_VERIFICATION_NEEDS_CHANGE = "farm_verification_needs_change"
    DELIVERY_PARTNER_AUTO_OFFLINE = "delivery_partner_auto_offline"
    DELIVERY_PARTNER_SUSPENDED = "delivery_partner_suspended"
    DELIVERY_PARTNER_REACTIVATED = "delivery_partner_reactivated"
    DELIVERY_REQUESTED = "delivery_requested"
    DELIVERY_ACCEPTED = "delivery_accepted"
    DELIVERY_REJECTED = "delivery_rejected"
    DELIVERY_EXPIRED = "delivery_expired"
    DELIVERY_WAITING_FOR_PARTNER = "delivery_waiting_for_partner"
    DELIVERY_STARTED = "delivery_started"
    DELIVERY_DELIVERED = "delivery_delivered"
    DELIVERY_ATTEMPT_FAILED = "delivery_attempt_failed"
    DELIVERY_FAILED = "delivery_failed"
    DELIVERY_FAILED_REFUND_DUE = "delivery_failed_refund_due"
    DELIVERY_RETURNED = "delivery_returned"
    DELIVERY_STOP_ADDED = "delivery_stop_added"
    DELIVERY_INSTANT_STOP_ADDED = "delivery_instant_stop_added"
    DELIVERY_STOP_CANCELLED = "delivery_stop_cancelled"
    DELIVERY_RUN_OFFERED = "delivery_run_offered"
    DELIVERY_RUN_ACCEPTED = "delivery_run_accepted"
    DELIVERY_RUN_NOT_ACCEPTED = "delivery_run_not_accepted"
    DELIVERY_RUN_ESCALATED = "delivery_run_escalated"
    DELIVERY_RUN_FINISHED_BY_ADMIN = "delivery_run_finished_by_admin"
    DELIVERY_ROUTE_ASSIGNED = "delivery_route_assigned"
    DELIVERY_ROUTE_UNASSIGNED = "delivery_route_unassigned"
    DELIVERY_STOP_RESCHEDULED = "delivery_stop_rescheduled"
    DELIVERY_CASH_RECEIVED = "delivery_cash_received"
    DELIVERY_OFFERED = "delivery_offered"
    DELIVERY_PARTNER_CANCELLED = "delivery_partner_cancelled"
    DELIVERY_PARTNER_CANCELLED_REFUND_DUE = "delivery_partner_cancelled_refund_due"
    DELIVERY_NO_PARTNER_ESCALATED = "delivery_no_partner_escalated"
    DELIVERY_CANCELLATION_ESCALATED = "delivery_cancellation_escalated"
    DELIVERY_CANCELLED_REFUND_DUE = "delivery_cancelled_refund_due"
    DELIVERY_FEE_REFUND_DUE = "delivery_fee_refund_due"
    DELIVERY_SELF_PICKUP_CHOSEN = "delivery_self_pickup_chosen"
    DELIVERY_PICKED_UP = "delivery_picked_up"
    DELIVERY_PICKUP_CONFIRMED = "delivery_pickup_confirmed"
    DELIVERY_PARCEL_RETURNED = "delivery_parcel_returned"
    DELIVERY_STARTED_WITH_REPRESENTATIVE = "delivery_started_with_representative"
    REPRESENTED_DELIVERY_STARTED = "represented_delivery_started"
    REPRESENTED_DELIVERY_ATTEMPT_FAILED = "represented_delivery_attempt_failed"
    REPRESENTED_DELIVERY_DELIVERED = "represented_delivery_delivered"
    LOST_FOUND_NEARBY = "lost_found_nearby"
    LOST_FOUND_RESOLVED = "lost_found_resolved"
    LOST_FOUND_FOUND = "lost_found_found"
    LOST_FOUND_CLAIMED = "lost_found_claimed"
    LOST_FOUND_CLOSED = "lost_found_closed"
    PLUGIN_APPROVAL_REQUESTED = "plugin_approval_requested"
    PLUGIN_APPROVAL_APPROVED = "plugin_approval_approved"
    PLUGIN_APPROVAL_REJECTED = "plugin_approval_rejected"
    BOOKING_REQUESTED = "booking_requested"
    BOOKING_CONFIRMED = "booking_confirmed"
    BOOKING_REJECTED = "booking_rejected"
    BOOKING_CANCELLED = "booking_cancelled"
    BOOKING_COMPLETED = "booking_completed"
    BOOKING_PAID = "booking_paid"
    BOOKING_REFUND_PENDING = "booking_refund_pending"
    BOOKING_REFUNDED = "booking_refunded"
    BOOKING_REFUND_REQUESTED = "booking_refund_requested"
    BOOKING_REFUND_COMPLETED = "booking_refund_completed"
    COD_DUES_OWED = "cod_dues_owed"
    DUES_STATEMENT = "dues_statement"
    DUES_PAID = "dues_paid"
    PAYOUT_PAID = "payout_paid"
    PARTNER_STATEMENT_PAYOUT = "partner_statement_payout"
    PARTNER_STATEMENT_TO_PAY = "partner_statement_to_pay"
    ORDER_RETURNING = "order_returning"
    ORDER_BACK_AT_PICKUP = "order_back_at_pickup"
    REPRESENTED_ORDER_BACK_AT_PICKUP = "represented_order_back_at_pickup"
    ORDER_COLLECTED = "order_collected"
    ORDER_HANDED_OVER = "order_handed_over"
    RETURNED_ORDER_CANCELLED = "returned_order_cancelled"
    RETURNED_ORDER_REFUND_DUE = "returned_order_refund_due"


class Notification(Base, UUIDPrimaryKeyMixin):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_recipient_id", "recipient_id"),
        Index(
            "ix_notifications_recipient_id_unread",
            "recipient_id",
            postgresql_where=text("is_read IS FALSE"),
        ),
    )

    recipient_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    actor_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    type: Mapped[NotificationType] = mapped_column(
        Enum(
            NotificationType,
            name="notification_type",
            native_enum=True,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        )
    )
    entity_type: Mapped[str | None] = mapped_column(String(100))
    entity_id: Mapped[UUID | None] = mapped_column()
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB())
    is_read: Mapped[bool] = mapped_column(Boolean(), default=False)
    read_at: Mapped[datetime | None] = mapped_column(default=None)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), index=True)
