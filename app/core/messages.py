class AuthMessages:
    LOGIN_SUCCESSFUL = "Login successful"
    PROFILE_RETRIEVED = "User profile retrieved"
    LOGGED_OUT = "Logged out"
    ACTIVE_ON_ANOTHER_DEVICE = (
        "Your account is signed in on another device. "
        "Continue to sign in here and sign out the other device."
    )
    INVALID_CREDENTIALS = "Invalid email or password"
    ACCOUNT_INACTIVE = "Account is not active"
    EMAIL_NOT_VERIFIED = "Please verify your email before logging in"
    MISSING_TOKEN = "Please login to proceed"
    INVALID_TOKEN = "Invalid or expired token"
    PERMISSION_DENIED = "You do not have permission to perform this action"
    EMAIL_VERIFIED = "Email verified successfully"
    EMAIL_ALREADY_VERIFIED = "Email is already verified"
    INVALID_OR_EXPIRED_OTP = "Invalid or expired verification code"
    OTP_MAX_ATTEMPTS_EXCEEDED = "Too many incorrect attempts. Request a new verification code."
    OTP_RESEND_COOLDOWN = "Please wait {seconds} seconds before requesting another code"
    VERIFICATION_CODE_SENT = "Verification code sent. Please check your email."
    PASSWORD_RESET_CODE_REQUESTED = (
        "If an account exists for this email, a password reset code has been sent."
    )
    PASSWORD_RESET_COMPLETED = "Password updated. Please log in with your new password."
    TOKEN_REFRESHED = "Token refreshed"
    INVALID_REFRESH_TOKEN = "Invalid or expired refresh token"
    SIGNED_IN_ELSEWHERE = (
        "Your account was signed in on another device, so you were signed out here. "
        "Sign in again to continue."
    )
    REGISTRATION_REQUIRED = "Verification successful. Please complete your registration."
    REGISTRATION_COMPLETED = "Registration completed"
    INVALID_REGISTRATION_TOKEN = "Registration session is invalid or has expired"
    PHONE_OTP_SENT = "Verification code sent. Please check your messages."
    PHONE_OTP_RATE_LIMITED = "Too many verification codes requested. Please try again later."
    SMS_UNAVAILABLE = "Phone sign-in is temporarily unavailable"
    SMS_SEND_FAILED = "We could not send the verification code. Please try again later."
    PHONE_ALREADY_REGISTERED = "This phone number is already registered"
    PHONE_ALREADY_VERIFIED = "This phone number is already verified on your account"
    PHONE_VERIFIED = "Phone number verified"
    GOOGLE_TOKEN_INVALID = "Google sign-in could not be verified"
    GOOGLE_UNAVAILABLE = "Google sign-in is temporarily unavailable"
    GOOGLE_EMAIL_NOT_VERIFIED = "Your Google account email is not verified"
    GOOGLE_ACCOUNT_EXISTS = (
        "An account already uses this email. Sign in with your existing method, "
        "then link Google from your account."
    )
    GOOGLE_IDENTITY_IN_USE = "This Google account is already linked to another account"
    GOOGLE_ALREADY_LINKED = "A different Google account is already linked to your account"
    GOOGLE_LINKED = "Google account linked"


class UserMessages:
    REGISTERED = "Registration successful. Please check your email for the verification code."
    CREATED = "User created"
    RETRIEVED = "User retrieved"
    LIST_RETRIEVED = "Users retrieved"
    UPDATED = "User updated"
    PROFILE_UPDATED = "Profile updated"
    PROFILE_RETRIEVED = "Profile retrieved"
    PROFILE_IMAGE_UPDATED = "Profile image updated"
    PROFILE_IMAGE_REMOVED = "Profile image removed"
    ROLES_UPDATED = "User roles updated"
    DELETED = "User deleted"
    NOT_FOUND = "User not found"
    PRIVATE_ACCOUNT = "This account is private"
    EMAIL_TAKEN = "Email is already registered"
    EMAIL_DOMAIN_NOT_ALLOWED = "Registration is not allowed for this email provider"
    PHONE_TAKEN = "Phone number is already registered"
    CANNOT_DELETE_SELF = "Cannot delete your own account"
    UNKNOWN_ROLE_IDS = "Unknown role id(s): {ids}"
    DEFAULT_ROLE_MISSING = "Default role is not configured"
    ADMIN_ROLE_CHANGE_FORBIDDEN = "Only a Super Admin can grant or remove administrative roles"
    SUPER_ADMIN_PROTECTED = "Only a Super Admin can modify a Super Admin account"
    SINGLE_ROLE_ONLY = "A user can hold only one role"
    PARTNER_REMOVED_IN_ROLE_MANAGEMENT = (
        "Remove a Delivery Partner from Role management, with a reason"
    )
    NATIVE_ADMIN_ROLE_MANAGED_BY_NATIVE_PLACE = (
        "The Native Admin role can only be granted or removed through a native place"
    )


class UserFollowMessages:
    FOLLOWED = "User followed"
    UNFOLLOWED = "User unfollowed"
    REQUESTED = "Follow request sent"
    REQUEST_CANCELLED = "Follow request cancelled"
    REQUEST_ACCEPTED = "Follow request accepted"
    REQUEST_DECLINED = "Follow request declined"
    INCOMING_REQUESTS_RETRIEVED = "Follow requests retrieved"
    STATUS_RETRIEVED = "Follow status retrieved"
    FOLLOWERS_RETRIEVED = "Followers retrieved"
    FOLLOWING_RETRIEVED = "Following retrieved"
    COUNTS_RETRIEVED = "Follow counts retrieved"
    CONNECTS_RETRIEVED = "Connects retrieved"
    ALREADY_FOLLOWING = "You are already following this user"
    ALREADY_REQUESTED = "You have already requested to follow this user"
    NOT_FOLLOWING_OR_REQUESTED = "You are not following or requesting to follow this user"
    REQUEST_NOT_FOUND = "Follow request not found"
    CANNOT_FOLLOW_SELF = "You cannot follow yourself"
    CANNOT_UNFOLLOW_SELF = "You cannot unfollow yourself"


class RoleMessages:
    CREATED = "Role created"
    RETRIEVED = "Role retrieved"
    LIST_RETRIEVED = "Roles retrieved"
    UPDATED = "Role updated"
    PERMISSIONS_UPDATED = "Role permissions updated"
    DELETED = "Role deleted"
    NOT_FOUND = "Role not found"
    NAME_TAKEN = "Role name is already in use"
    SLUG_TAKEN = "Role slug is already in use"
    SYSTEM_ROLE_PROTECTED = "Built-in roles cannot be deleted"
    ADMIN_ROLE_PROTECTED = "Only a Super Admin can change an administrative role"
    UNKNOWN_PERMISSION_IDS = "Unknown permission id(s): {ids}"


class PermissionMessages:
    CREATED = "Permission created"
    RETRIEVED = "Permission retrieved"
    LIST_RETRIEVED = "Permissions retrieved"
    UPDATED = "Permission updated"
    DELETED = "Permission deleted"
    NOT_FOUND = "Permission not found"
    NAME_TAKEN = "Permission name is already in use"


class SettingMessages:
    CREATED = "Setting created"
    RETRIEVED = "Setting retrieved"
    LIST_RETRIEVED = "Settings retrieved"
    UPDATED = "Setting updated"
    DELETED = "Setting deleted"
    NOT_FOUND = "Setting not found"
    KEY_TAKEN = "Setting key is already in use"
    PUBLICATION_RETRIEVED = "Publication settings retrieved"
    DELIVERY_PARTNER_RETRIEVED = "Delivery Partner settings retrieved"
    PARTICIPATION_RETRIEVED = "Participation settings retrieved"
    AMOUNT_INVALID = "{key} must be an amount between 0 and {maximum} with at most 2 decimals"
    WHOLE_NUMBER_INVALID = "{key} must be a whole number between {minimum} and {maximum}"
    RANKING_WEIGHTS_INVALID = (
        "{key} must be a JSON object of whole numbers for {names} that add up to {total}"
    )


class PageMessages:
    CREATED = "Page created"
    RETRIEVED = "Page retrieved"
    LIST_RETRIEVED = "Pages retrieved"
    UPDATED = "Page updated"
    IMAGE_UPDATED = "Page image updated"
    DELETED = "Page deleted"
    NOT_FOUND = "Page not found"
    SLUG_TAKEN = "Page slug is already in use"


class PostMessages:
    CREATED = "Post created"
    RETRIEVED = "Post retrieved"
    LIST_RETRIEVED = "Posts retrieved"
    UPDATED = "Post updated"
    DELETED = "Post deleted"
    NOT_FOUND = "Post not found"
    NOT_OWNER = "You do not have permission to modify this post"
    SCHEDULED_AT_REQUIRED = "scheduled_at is required when status is scheduled"
    LOCATION_INCOMPLETE = "latitude and longitude must be provided together"
    RADIUS_REQUIRES_LOCATION = "radius_km requires latitude and longitude"
    MEDIA_RETRIEVED = "Post media retrieved"
    MEDIA_REMOVED = "Post media removed"
    MEDIA_NOT_FOUND = "Post media not found"
    TOO_MANY_VIDEO_THUMBNAILS = "Each video can have at most one thumbnail image"
    DUPLICATE_CONTENT = "You already have a post with this exact content"
    PRIVATE_REQUIRES_NATIVE_PLACE = "Set your primary native place to create a private post"
    ADMIN_CREATED = "Post created by admin"
    ADMIN_LIST_RETRIEVED = "Posts retrieved"
    BLOCKED = "Post blocked"
    UNBLOCKED = "Post unblocked"
    ALREADY_BLOCKED = "Post is already blocked"
    NOT_BLOCKED = "Post is not blocked"
    ONLY_PUBLISHED_CAN_BE_BLOCKED = "Only a published post can be blocked"
    BLOCKED_NOT_EDITABLE = "A blocked post cannot be edited"
    STATUS_BLOCKED_NOT_ALLOWED = "A post cannot be set to blocked directly"


class ExploreMessages:
    BUSINESSES_RETRIEVED = "Nearby businesses retrieved"
    BUSINESS_RETRIEVED = "Business retrieved"


class BusinessMessages:
    CREATED = "Business created"
    RETRIEVED = "Business retrieved"
    LIST_RETRIEVED = "Businesses retrieved"
    CATEGORIES_RETRIEVED = "Business categories retrieved"
    UPDATED = "Business updated"
    DELETED = "Business deleted"
    NOT_FOUND = "Business not found"
    NOT_OWNER = "You do not have permission to access this business"
    ROLE_NOT_VERIFIED = "Select the Business / Service Provider role to create a business"
    PUBLISH_REQUIRES_VERIFIED_ROLE = (
        "Your Business / Service Provider role must be approved before you can publish a business"
    )
    INACTIVE = "This business is not active"
    APPROVED = "Business approved"
    REJECTED = "Business rejected"
    RESUBMITTED = "Business resubmitted for verification"
    COUNTS_RETRIEVED = "Business counts retrieved"
    ADMIN_CREATED = "Business created and assigned to the owner"
    OWNER_NOT_BUSINESS_USER = "The owner must be an active Business / Service Provider user"
    OUTSIDE_JURISDICTION = "The business location must be inside your native place"
    ESCALATED = "Business escalated to Super Admin"
    ALREADY_ESCALATED = "Business is already escalated"
    ESCALATED_REQUIRES_SUPER_ADMIN = "An escalated business can only be resolved by a Super Admin"
    DOCUMENT_REVIEWED = "Business document reviewed"
    NOT_PENDING = "Only businesses awaiting verification can be reviewed"
    NOT_REJECTED = "Only rejected businesses can be resubmitted"
    NOT_VERIFIED = "A business must be verified before it can be activated"
    JURISDICTION_NOT_SET = "Set your primary native place to review businesses in your area"
    PENDING_REVIEW_EXISTS = (
        "You already have a business awaiting admin verification. "
        "You can create another once it is approved"
    )
    NAME_ALREADY_USED = "You already have a business with this name"
    INVALID_CATEGORY = "Category does not exist or is not active"
    LOCATION_INCOMPLETE = "latitude and longitude must be provided together"
    OUTSIDE_COVERAGE = "The business location must be inside a supported village"
    LOCATION_REQUIRED = (
        "Pin the business location on the map before submitting it for verification"
    )
    APPROVE_NEEDS_LOCATION = (
        "This business has no map location. Reject it so the owner pins one and resubmits"
    )
    RADIUS_REQUIRES_LOCATION = "radius_meters requires latitude and longitude"
    DOCUMENT_ADDED = "Business document added"
    DOCUMENTS_RETRIEVED = "Business documents retrieved"
    DOCUMENT_DELETED = "Business document deleted"
    DOCUMENT_NOT_FOUND = "Business document not found"
    DOCUMENT_TYPES_MISMATCH = "Send one document_types entry for each document"
    IMAGE_ADDED = "Business image added"
    IMAGES_RETRIEVED = "Business images retrieved"
    IMAGE_DELETED = "Business image deleted"
    IMAGE_NOT_FOUND = "Business image not found"


class CategoryMessages:
    CREATED = "Category created"
    UPDATED = "Category updated"
    DELETED = "Category deleted"
    LIST_RETRIEVED = "Categories retrieved"
    SUGGESTED = "Category suggestion submitted for review"
    PENDING_LIST_RETRIEVED = "Pending category suggestions retrieved"
    APPROVED = "Category approved"
    REJECTED = "Category rejected"
    NOT_PENDING = "Only pending categories can be approved or rejected"
    NOT_PUBLISHED = "Only published categories can be activated or deactivated"
    NOT_FOUND = "Category not found"
    PARENT_FILTER_CONFLICT = "Provide either parent_id or parent_slug, not both"
    OUTSIDE_ROOT = "Category must belong to the '{root}' category"
    PARENT_NOT_FOUND = "Parent category does not exist"
    PARENT_INACTIVE = "Parent category is not published and active"
    SELF_PARENT = "A category cannot be its own parent"
    CIRCULAR_HIERARCHY = "A category cannot be moved under one of its own descendants"
    DUPLICATE_NAME = "A category with this name already exists under the same parent"
    HAS_CHILDREN = "Category has child categories and cannot be deleted"
    IN_USE = "Category is used by businesses and cannot be deleted; deactivate it instead"
    INVALID_PARENT_ID = "parent_id must be a category id or 'null'"
    INACTIVE_LIST_FORBIDDEN = "You do not have permission to list inactive categories"
    BOUND_TO_PLUGIN = (
        "Category is used by a business plugin and cannot be deleted; deactivate it instead"
    )
    CORE_CATEGORY_MISPLACED = (
        "Core category '{slug}' exists but is not a published child of '{parent}'; resolve it first"
    )
    CORE_CATEGORY_CONFLICT = (
        "Category '{name}' already exists with slug '{slug}'; expected slug '{expected}'"
    )


class TagMessages:
    INVALID_NAME = "Tag names must contain at least one letter or number"


class PostCommentMessages:
    CREATED = "Comment added"
    LIST_RETRIEVED = "Comments retrieved"
    DELETED = "Comment deleted"
    NOT_FOUND = "Comment not found"
    NOT_OWNER = "You do not have permission to delete this comment"
    PARENT_NOT_FOUND = "Parent comment not found"


class PostCommentLikeMessages:
    LIKED = "Comment liked"
    UNLIKED = "Comment unliked"
    NOT_FOUND = "Comment like not found"


class PostReactionMessages:
    REACTED = "Reaction saved"
    REACTION_REMOVED = "Reaction removed"
    NOT_FOUND = "Reaction not found"


class PostShareMessages:
    SHARED = "Post shared"


class LostFoundMessages:
    CREATED = "Report created"
    RETRIEVED = "Report retrieved"
    LIST_RETRIEVED = "Reports retrieved"
    UPDATED = "Report updated"
    RESOLVED = "Report marked as resolved"
    DELETED = "Report deleted"
    NOT_FOUND = "Report not found"
    NOT_OWNER = "You do not have permission to change this report"
    ALREADY_RESOLVED = "This report is already resolved"
    RESOLVED_READ_ONLY = "A resolved report can no longer be changed"
    RESPONDED = "The author of the report has been notified"
    CANNOT_RESPOND_OWN = "You cannot respond to your own report"
    ALREADY_RESPONDED = "You have already responded to this report"
    IMAGE_ADDED = "Image added"
    IMAGE_DELETED = "Image deleted"
    IMAGE_NOT_FOUND = "Image not found"
    TOO_MANY_IMAGES = "A report can have at most {limit} images"
    DATE_IN_FUTURE = "The date cannot be in the future"
    LOCATION_INCOMPLETE = "latitude and longitude must be provided together"
    RADIUS_REQUIRES_LOCATION = "radius_km requires latitude and longitude"


class DealMessages:
    CREATED = "Deal created"
    TYPE_REQUIRED = "Choose a deal type: deal or bulk deal"
    CATEGORIES_NOT_SET_UP = "Deals cannot be created yet. Please contact support"
    RETRIEVED = "Deal retrieved"
    LIST_RETRIEVED = "Deals retrieved"
    COUNTS_RETRIEVED = "Deal counts retrieved"
    ADMIN_LIST_RETRIEVED = "All deals retrieved"
    UPDATED = "Deal updated"
    DELETED = "Deal deleted"
    CANCELLED = "Deal cancelled"
    CLOSED = "Deal closed"
    UNPUBLISHED = "Deal unpublished and moved back to draft"
    SUBMITTED = "Deal submitted for acceptance"
    INVITATIONS_RETRIEVED = "Deal invitations retrieved"
    ACCEPTED_LIST_RETRIEVED = "Accepted deals retrieved"
    ACCEPTED = "Deal accepted and published"
    ACCEPTED_FOR_REVIEW = (
        "Deal accepted. It is published as soon as a nearby business agrees to take part"
    )
    ROUTE_DELIVERY_UPDATED = "Route delivery updated"
    PUBLISHED = "Deal published"
    NOT_IN_REVIEW = "This deal is not awaiting review"
    NOT_REVIEWER = "Only the Promoter reviewing this deal can do this"
    ROUTE_IS_ONLY_OPTION = "Route delivery is the only delivery option on this deal"
    DECLINED = "Deal declined"
    ITEM_ADDED = "Deal item added"
    ITEM_UPDATED = "Deal item updated"
    ITEM_DELETED = "Deal item deleted"
    ITEM_PHOTO_SET = "Item photo saved"
    ITEM_PHOTO_REMOVED = "Item photo removed"
    ITEM_PHOTO_NOT_FOUND = "This item has no photo"
    ITEM_IMAGES_MISMATCH = "Each item image must be used by an item through image_index"
    IMAGE_ADDED = "Deal image added"
    IMAGE_DELETED = "Deal image deleted"
    THUMBNAIL_SET = "Deal thumbnail updated"
    NOT_FOUND = "Deal not found"
    ITEM_NOT_FOUND = "Deal item not found"
    IMAGE_NOT_FOUND = "Deal image not found"
    NOT_OWNER = "You do not have permission to manage this deal"
    NOT_DRAFT = "Only draft deals can be changed"
    NOT_PENDING = "This deal is no longer awaiting acceptance"
    NOT_CANCELLABLE = "Only pending or published deals can be cancelled"
    NOT_CLOSABLE = "Only published deals can be closed"
    NOT_UNPUBLISHABLE = "Only published deals can be unpublished"
    PAYMENT_IN_PROGRESS = (
        "A customer is paying for an order on this deal right now. Try again in a few minutes"
    )
    HAS_PARTICIPANTS = (
        "People have already joined this deal, so it can't be unpublished. Cancel it instead"
    )
    ITEM_HAS_ORDERS = "This item has orders and can't be removed"
    DEAL_CLOSED = "This deal has been closed"
    ITEMS_REQUIRED = "Add at least one item before submitting the deal"
    THUMBNAIL_REQUIRED = "Add a thumbnail image before submitting the deal"
    TOO_MANY_ITEMS = "A deal can have at most {limit} items"
    TOO_MANY_IMAGES = "A deal can have at most {limit} images"
    DEAL_PRICE_ABOVE_ORIGINAL = "deal_price cannot be higher than original_price"
    VALID_UNTIL_IN_PAST = "valid_until must be in the future"
    END_BEFORE_START = "valid_until must be after starts_at"
    PICKUP_OR_DELIVERY_REQUIRED = "Provide pickup_location or delivery_details"
    DELIVERY_OPTIONS_DUPLICATE = "delivery_options must not repeat an option"
    DELIVERY_OPTIONS_REQUIRED = "Choose at least one delivery option: {allowed}"
    DELIVERY_OPTIONS_NOT_ALLOWED = (
        "These delivery options do not fit who delivers the deal: {options}. Choose from: {allowed}"
    )
    DELIVERY_PARTNER_HAS_NO_OPTIONS = (
        "A deal delivered directly by a Delivery Partner has no delivery options to choose"
    )
    HELD_FOR_REVIEW = (
        "Your recent ratings are low, so an admin reviews this deal before it goes live. "
        "You are told when it is published or sent back"
    )
    NOT_HELD_FOR_REVIEW = "This deal is not waiting for an admin review"
    REVIEW_PUBLISHED = "Deal published after review"
    REVIEW_REJECTED = "Deal sent back to the seller's drafts"
    SELF_PICKUP_NEEDS_LOCATION = "pickup_location is required when self pickup is offered"
    PICKUP_COORDINATES_INCOMPLETE = "Provide both pickup_latitude and pickup_longitude"
    PICKUP_COORDINATES_REQUIRED = "Pin the pickup location on the map before submitting the deal"
    BUSINESS_LOCATION_REQUIRED = (
        "The business has no map location yet. Its owner must pin it before deals can be "
        "submitted for it"
    )
    SELLER_NOT_VERIFIED = "Complete your seller verification before creating or submitting a deal"
    FARM_NOT_VERIFIED = "Complete your farm fresh verification before offering pre-booking"
    PRE_BOOKING_BULK_ONLY = "Pre-booking is only available on a bulk deal"
    BUSINESS_NOT_VERIFIED = "This business must be verified before deals can be sold for it"
    PAYOUT_ACCOUNT_REQUIRED = "Add your bank account or UPI ID before creating or submitting a deal"
    BUSINESS_PAYOUT_ACCOUNT_REQUIRED = (
        "The business has no bank account or UPI ID yet. Its owner must add it before deals can "
        "be created or submitted for it"
    )
    BUSINESS_NOT_OWNED = (
        "You can only create deals for your own business, or as a promoter for a business "
        "in your primary native village"
    )
    NOT_BUSINESS_OWNER = "Only the business owner can do this"
    NOT_PUBLISHED = "Only a published deal can be blocked"
    NOT_BLOCKED = "Only a blocked deal can be sent for republish approval"
    NOT_AWAITING_OWNER = "This deal is not waiting for the business owner's approval"
    BLOCKED_BY_OWNER = "Deal blocked"
    REPUBLISH_REQUESTED = "Republish requested. The business owner must approve it."
    REPUBLISH_APPROVED = "Deal approved and published again"
    REPUBLISH_REJECTED = "Republish rejected. The deal stays blocked."
    HELD = "Deal put on hold"
    HOLD_RELEASED = "Hold released. The deal is published again."
    HOLDS_RETRIEVED = "Deal hold history retrieved"
    NOT_HOLDABLE = "Only a published deal can be put on hold"
    NOT_ON_HOLD = "This deal is not on hold"
    ON_HOLD = "This deal is on hold right now"
    CANNOT_HOLD = "Only an admin or the promoter who accepted this deal can put it on hold"
    CANNOT_RELEASE_HOLD = "Only the person who placed this hold or an admin can release it"
    PROMOTABLE_BUSINESSES_RETRIEVED = "Businesses you can create deals for retrieved"
    PRIMARY_NATIVE_REQUIRED = "Set your primary native place before creating or submitting a deal"
    SECONDARY_NATIVE_NOT_SET = "You have not set a secondary native place"
    NOT_ACCEPTOR = "Your account role cannot accept deals"
    NOT_ELIGIBLE = "You are not eligible to accept this deal"
    INVITATION_NOT_FOUND = "You have not been invited to accept this deal"
    INVITATION_CLOSED = "This invitation is no longer open"
    NO_PROMOTER_NEARBY = "No Promoter nearby could take this deal, so it is back in your drafts"
    NO_BUSINESS_NEARBY = (
        "No business nearby could take part in this deal, so it is back in your drafts"
    )
    SUBMITTED_AWAITING_BUSINESS = (
        "Deal submitted. It is published as soon as a nearby business agrees to take part"
    )
    AWAITING_BUSINESS = "A business must agree to take part before this deal can be published"
    ORDER_PLACED = "Order placed"
    ITEM_NAME_REQUIRED = "Each item needs a name unless it references a product"
    PRODUCT_DEAL_PRICE_REQUIRED = "Product items need a deal_price"
    PRODUCT_QUANTITY_REQUIRED = "Product items need a quantity"
    PRODUCT_ITEM_FIELDS_LOCKED = (
        "Product items take their name, unit and original_price from the product"
    )
    ITEMS_MUST_BE_PRODUCTS = "Deals for a business can only contain that business's products"
    PRODUCT_ITEMS_NEED_BUSINESS = "Only deals for a business can contain products"
    BUSINESS_LOCKED_BY_ITEMS = "Remove the deal's items before changing its business"
    COMMERCE_UNAVAILABLE = "This business cannot sell products through deals"
    PRODUCT_NOT_FOUND = "Product not found for this business"
    PRODUCT_INACTIVE = "Product '{name}' is not active"
    PRODUCT_DUPLICATED = "A product can only appear once in a deal"
    PRODUCT_PRICE_CHANGED = "deal_price for '{name}' is higher than the product's selling price"
    NOT_PUBLISHED = "Only published deals can be ordered"
    NOT_STARTED = "This deal has not started yet"
    ENDED = "This deal has ended"
    ORDER_ITEMS_DUPLICATED = "Each deal item can only appear once in an order"
    ORDER_ITEM_NOT_ORDERABLE = "Deal item '{name}' cannot be ordered"
    ALL_ITEMS_REQUIRED = "This deal is sold together. Order every item in the same quantity"
    ALL_TOGETHER_NEEDS_PRICE = "'{name}' needs a deal_price because this deal is sold together"
    ORDER_ITEM_LIMIT_EXCEEDED = "Only {remaining} of '{name}' left in this deal"
    JOINED = "You joined the deal"
    LEFT = "You left the deal"
    JOINED_LIST_RETRIEVED = "Joined deals retrieved"
    PARTICIPANTS_RETRIEVED = "Deal participants retrieved"
    CANNOT_JOIN_OWN = "You cannot join your own deal"
    CANNOT_JOIN_ACCEPTED = "You cannot join a deal you accepted for publishing"
    ALREADY_JOINED = "You have already joined this deal"
    NOT_JOINED = "You have not joined this deal"
    JOIN_REQUIRED = "Join this deal before adding items or placing an order"
    LEAVE_BLOCKED_BY_ORDERS = "You cannot leave a deal while you have an order on it"


class BookingMessages:
    PLACED = "Booking requested"
    RETRIEVED = "Booking retrieved"
    LIST_RETRIEVED = "Bookings retrieved"
    CONFIRMED = "Booking confirmed"
    REJECTED = "Booking rejected"
    CANCELLED = "Booking cancelled"
    COMPLETED = "Booking completed"
    NOT_FOUND = "Booking not found"
    UNAVAILABLE = "This business does not take bookings"
    ITEM_UNAVAILABLE = "This item cannot be booked right now"
    BUSINESS_NOT_ACTIVE = "This business is not accepting bookings"
    OWN_BUSINESS = "You cannot book your own business"
    START_IN_PAST = "The start date cannot be in the past"
    END_BEFORE_START = "The end date cannot be before the start date"
    NOT_BUSINESS_OWNER = "Only the business owner can respond to a booking"
    NOT_YOUR_BOOKING = "You can only access your own bookings"
    NOT_REQUESTED = "Only a requested booking can be confirmed or rejected"
    NOT_CONFIRMED = "Only a confirmed booking can be completed or cancelled by the business"
    NOT_CANCELLABLE = "This booking can no longer be cancelled"
    CANCEL_AFTER_START = (
        "A paid booking can only be cancelled before its start date; contact the business"
    )
    CANCELLATION_QUOTE_RETRIEVED = "Cancellation details retrieved"
    PAYMENT_STILL_OPEN = (
        "The payment for this booking could not be closed right now; try again in a moment"
    )


class BookingRefundMessages:
    LIST_RETRIEVED = "Booking refunds retrieved"
    RETRIEVED = "Booking refund retrieved"
    MARKED_REFUNDED = "Refund marked as completed"
    NOT_FOUND = "Booking refund not found"
    NOT_PENDING = "Only a pending refund can be marked as refunded"
    AMOUNT_ABOVE_PAID = "The refund cannot be more than the {paid} the customer paid"
    ADJUSTMENT_REASON_REQUIRED = (
        "Give a reason when the refund differs from the calculated {calculated}"
    )


class PaymentMessages:
    LINK_DESCRIPTION = (
        "{item} · {party_size} × {unit_price} = {subtotal} + tax {tax_percent}% {tax_amount}"
    )
    RECEIVED = "Payment received"
    STATUS_RETRIEVED = "Payment status retrieved"
    WEBHOOK_PROCESSED = "Webhook processed"
    NO_PAYMENT = "No payment link was found"
    SIGNATURE_INVALID = "The payment signature is invalid"
    GATEWAY_FAILED = "The payment gateway could not be reached; try again"
    GATEWAY_DISABLED = "Online payment is not configured"
    ORDER_LINK_DESCRIPTION = (
        "Order {order_number} · items {items_total} (incl. tax {tax_amount})"
        " + delivery {delivery_fee}"
    )


class OrderMessages:
    RETRIEVED = "Order retrieved"
    DEAL_CANCELLED_REASON = "The deal was cancelled"
    LIST_RETRIEVED = "Orders retrieved"
    COUNTS_RETRIEVED = "Order counts retrieved"
    PLACED = "Order placed"
    PRODUCTS_DUPLICATED = "Each product can only appear once in an order"
    STATUS_UPDATED = "Order status updated"
    CANCELLED = "Order cancelled"
    NOT_FOUND = "Order not found"
    USE_CANCEL = "Use the cancel endpoint to cancel an order"
    PRE_BOOKED = "This is a pre-booked order. You can confirm it once the deal starts"
    SHIPPED_BY_PICKUP_CODE = "Enter the Delivery Partner's pickup code to hand this order over"
    DELIVERED_BY_COURIER = (
        "Delivered orders are completed by the delivery person with an OTP and a photo"
    )
    DELIVERED_BY_COLLECTION_OTP = (
        "Enter the collection OTP of the buyer or their representative to hand this order over"
    )
    COLLECTED = "Order handed over"
    COLLECTION_OTP_RENEWED = "Collection OTP renewed"
    COLLECTION_OTP_INVALID = "The collection OTP is not correct"
    COLLECTION_OTP_LOCKED = (
        "Too many wrong collection OTPs; ask the buyer or their representative for a new one"
    )
    COLLECTION_OTP_WITH_REPRESENTATIVE = "Your representative has the collection OTP for this order"
    NOT_COLLECTABLE = "This order is not waiting to be collected"
    TRANSITION_INVALID = "An order cannot move from '{current}' to '{target}'"
    NOT_CANCELLABLE = "An order with status '{current}' cannot be cancelled"
    CONFLICT = "The order could not be saved; try again"
    PAYMENT_REQUIRED = "This order is paid online; it can be shipped once the payment is received"
    PAYMENT_NOT_COMPLETED = "Online payment was not completed"
    REPRESENTATIVE_IS_SELF = "You cannot name yourself as the representative"
    REPRESENTATIVE_NOT_FOUND = "Representative not found"
    REPRESENTED_LIST_RETRIEVED = "Orders you are receiving retrieved"
    REPRESENTED_RETRIEVED = "Order you are receiving retrieved"


class DeliveryMessages:
    SETTINGS_RETRIEVED = "Delivery settings retrieved"
    SETTINGS_SAVED = "Delivery settings saved"
    OPTIONS_RETRIEVED = "Delivery options retrieved"
    OPTION_UNAVAILABLE = "This delivery option is not available for this deal right now"
    ADDRESS_REQUIRED = "Choose a delivery address for this delivery option"
    WORKING_DAYS_INVALID = "working_days must list each weekday once, from 1 (Monday) to 7 (Sunday)"
    END_BEFORE_START = "route_end_time must be after route_start_time"
    NOT_ALLOWED = "Your account role cannot manage delivery settings"
    PROMOTER_ONLY = "Only a verified Promoter can manage delivery vehicles, routes and requests"
    ROUTE_UNAVAILABLE = "Choose a route that is available for your delivery address"
    ROUTE_REQUIRED = "Choose a delivery route for this delivery option"
    ELIGIBLE_ROUTES_RETRIEVED = "Available delivery routes retrieved"
    NEARBY_ROUTES_RETRIEVED = "Delivery routes serving this location retrieved"
    NEAR_MISS_ROUTES_RETRIEVED = "Routes just outside this address retrieved"
    INSTANT_TOO_FAR = "This address is too far from the pickup point for instant delivery"
    INSTANT_QUOTE_RETRIEVED = "Instant delivery fee retrieved"
    QUOTE_SOURCE_REQUIRED = "Send either deal_id or business_id"
    ACCESS_NOT_CONFIGURED = "Delivery settings are not configured. Please contact support."
    ROLES_INVALID = "delivery_settings_roles must be a JSON array of one or more role slugs"
    ROLE_UNKNOWN = "Role '{slug}' does not exist"
    ROLE_NOT_VERIFIABLE = (
        "Role '{slug}' has no verification workflow and cannot manage delivery settings"
    )


class DeliveryTeamMessages:
    COURIER_ONLY = "Only an approved Delivery Partner can use this"
    PROFILE_RETRIEVED = "Delivery Partner profile retrieved"
    ROUTES_RETRIEVED = "Assigned routes retrieved"
    ROUTE_RETRIEVED = "Assigned route retrieved"
    SUMMARY_RETRIEVED = "Delivery summary retrieved"
    STATEMENT_RETRIEVED = "Delivery Partner statement retrieved"
    DATE_RANGE_INVALID = "date_from must be on or before date_to"
    DATE_FILTERS_CONFLICT = "Use either delivery_date or date_from/date_to, not both"
    REQUESTS_RETRIEVED = "Assigned delivery requests retrieved"
    REQUEST_RETRIEVED = "Assigned delivery request retrieved"


class DeliveryVehicleMessages:
    CREATED = "Vehicle added"
    LIST_RETRIEVED = "Vehicles retrieved"
    RETRIEVED = "Vehicle retrieved"
    UPDATED = "Vehicle updated"
    DELETED = "Vehicle deleted"
    NOT_FOUND = "Vehicle not found"
    INACTIVE = "This vehicle is deactivated; choose an active vehicle"
    NOT_VERIFIED_FOR_ACTIVATION = "A vehicle can be activated only after it is verified"
    IN_USE = "This vehicle is used by a route; deactivate it instead of deleting it"
    DOCUMENT_SAVED = "Vehicle document saved"
    DOCUMENT_NOT_FOUND = "Vehicle document not found"
    DOCUMENT_CONFLICT = "This document was just uploaded; reload the vehicle and try again"
    SUBMITTED = "Vehicle sent for verification"
    ALREADY_PENDING = "This vehicle is already waiting for verification"
    ALREADY_VERIFIED = "This vehicle is already verified"
    REGISTRATION_NUMBER_REQUIRED = "Add the registration number before sending this vehicle"
    DOCUMENTS_MISSING = "Upload these documents before sending this vehicle: {documents}"
    APPROVED = "Vehicle verified"
    REJECTED = "Vehicle rejected"
    NOT_PENDING = "This vehicle is not waiting for verification"
    CANNOT_REVIEW_OWN = "You cannot review your own vehicle"
    JURISDICTION_NOT_SET = "No native place is assigned to you to review Delivery Partners"


class DeliveryPartnerMessages:
    LIST_RETRIEVED = "Delivery Partners retrieved"
    RETRIEVED = "Delivery Partner retrieved"
    SUSPENDED = "Delivery Partner suspended"
    REACTIVATED = "Delivery Partner reactivated"
    NOT_FOUND = "Delivery Partner not found"
    ALREADY_SUSPENDED = "This Delivery Partner is already suspended"
    NOT_SUSPENDED = "This Delivery Partner is not suspended"


class PartnerAvailabilityMessages:
    SUSPENDED = "You are suspended as a Delivery Partner and cannot go online"
    RETRIEVED = "Availability retrieved"
    WENT_ONLINE = "You are online"
    WENT_OFFLINE = "You are offline"
    LOCATION_UPDATED = "Location updated"
    NOT_ONLINE = "You are offline; go online again"
    VEHICLE_NOT_VERIFIED = "Only a verified vehicle can be used to go online"
    VEHICLE_IN_USE = "Go offline before changing the vehicle you are online with"


class DeliveryRouteMessages:
    CREATED = "Route added"
    LIST_RETRIEVED = "Routes retrieved"
    RETRIEVED = "Route retrieved"
    UPDATED = "Route updated"
    DELETED = "Route deleted"
    NOT_FOUND = "Route not found"
    NO_NATIVE_PLACE = "Set your primary native place before creating a delivery route"
    NAME_TAKEN = "You already have a route with this name"
    PATH_TAKEN = "You already have a route with the same start and end points"
    HAS_OPEN_DELIVERIES = (
        "This route still has {count} open deliveries. Switch it off to stop new orders, and "
        "delete it once they are delivered, failed or cancelled"
    )


class DeliveryRequestMessages:
    LIST_RETRIEVED = "Delivery requests retrieved"
    RETRIEVED = "Delivery retrieved"
    RE_REQUESTED = "Delivery requested again"
    STOPS_RETRIEVED = "Route stops retrieved"
    LOCATION_UPDATED = "Route location updated"
    NOT_FOUND = "Delivery request not found"
    NO_DELIVERY = "This order has no delivery request"
    NOT_RETRYABLE = "Choose another route only after the delivery request was declined or expired"
    ORDER_CLOSED = "This order can no longer be delivered"
    STARTED = "Delivery started"
    COMPLETED = "Delivery completed"
    PROOF_NOT_FOUND = "No delivery proof for this order"
    ATTEMPT_PHOTO_NOT_FOUND = "No photo for this delivery attempt"
    NOT_DELIVERABLE = "This delivery cannot be changed in its current state"
    ALREADY_DELIVERED = "This delivery is already complete"
    ORDER_NOT_CONFIRMED = "The seller has not confirmed this order yet"
    TOO_EARLY = "This delivery is scheduled for a later day"
    NOT_STARTED = "Start the delivery first"
    OTP_INVALID = "The OTP is not correct"
    OTP_EXPIRED = "The OTP has expired; start the delivery again to send a new one"
    OTP_LOCKED = "Too many wrong OTPs; start the delivery again to send a new one"
    OTP_RESEND_TOO_SOON = (
        "The OTP was just sent to the customer; wait a little before sending it again"
    )
    CASH_NOT_CONFIRMED = "Confirm that you collected the cash for this order"
    ATTEMPT_RECORDED = "Delivery attempt recorded; it will be tried again"
    FAILED = "Delivery failed and the order was cancelled"
    FAILED_RETURN_PARCEL = "Delivery failed; bring the parcel back to the pickup point"
    NOTE_REQUIRED = "Add a note when the reason is 'other'"
    CASH_RETRIEVED = "Cash collected retrieved"
    CASH_DATE_RANGE_INVALID = "date_from must be on or before date_to"
    CASH_DATE_FILTERS_CONFLICT = "Use either collected_on or date_from/date_to, not both"
    CASH_IN_HAND_RETRIEVED = "Cash in hand retrieved"
    CASH_HANDOVER_RECORDED = "Cash received from the courier"
    CASH_HANDOVERS_RETRIEVED = "Cash handovers retrieved"
    NO_CASH_IN_HAND = "This courier has no cash to hand over"
    CASH_OWED_RETRIEVED = "Cash waiting for the Promoter's receipt retrieved"
    CASH_MARKED_RECEIVED = "Cash marked as received for the Promoter"
    CASH_AMOUNT_CHANGED = (
        "The courier's cash in hand has changed; refresh and confirm the new total"
    )
    RETURNED_CANCELLATION_REASON = "Delivery failed: {reason}"
    PARTNER_CANCELLATION_REASON = "Cancelled by the Delivery Partner"
    OFFERS_RETRIEVED = "Delivery offers retrieved"
    OFFER_ACCEPTED = "Delivery accepted"
    OFFER_REJECTED = "Delivery rejected"
    PARTNER_CANCELLED = "Delivery and order cancelled"
    CANNOT_CANCEL = "Only an instant delivery that has not been picked up can be cancelled"
    JOB_IN_PROGRESS = "Finish your current job before accepting another"
    SELF_PICKUP_CHOSEN = "Order changed to self pickup"
    NOT_UNSERVED = "This choice is available only after nobody accepted the delivery"
    SELF_PICKUP_UNAVAILABLE = "Self pickup is not available for this order"
    PARCEL_RETURNED = "Parcel return recorded"
    RETURN_NOT_PENDING = "There is no parcel to return for this delivery"
    FAIL_PHOTO_REQUIRED = "Add a photo of the failed delivery attempt"
    FAIL_BEFORE_PICKUP = (
        "Collect the order from the pickup point before reporting a failed delivery"
    )
    PICKUP_CONFIRMED = "Pickup confirmed"
    PICKUP_CODE_RENEWED = "Pickup code renewed"
    PICKUP_NOT_AWAITING = "This order is not waiting for a Delivery Partner to collect it"
    PICKUP_CODE_INVALID = "The pickup code is not correct"
    PICKUP_CODE_LOCKED = "Too many wrong pickup codes; ask the Delivery Partner for a new code"
    PICKUP_REQUIRED = "Have the seller confirm your pickup code before starting the delivery"
    MAX_ATTEMPTS_INVALID = "{key} must be a whole number from {minimum} to {maximum}"


class DeliveryRouteRunMessages:
    STARTED = "Route started"
    FINISHED = "Route finished"
    VEHICLE_REQUIRED = "Go online with a verified vehicle before accepting a run"
    VEHICLE_INACTIVE = "The vehicle for this run is switched off"
    NOT_RUN_DATE = "This run is not scheduled for today"
    RUN_NOT_FOUND = "Run not found"
    OFFERS_RETRIEVED = "Run offers retrieved"
    OFFER_ACCEPTED = "Run accepted"
    OFFER_REJECTED = "Run offer rejected"
    RETRY_STARTED = "Looking for a Delivery Partner again"
    NOT_UNASSIGNED = "Only a run that nobody accepted can be offered again"
    NO_STOPS_TO_OFFER = "This route has no stops for the run"
    NO_OPEN_STOPS = "This route has no stops to deliver today"
    ALREADY_RUNNING = "This route is already running"
    ANOTHER_RUNNING = "Finish your other route before starting this one"
    NOT_RUNNING = "This route is not running"
    OPEN_STOPS_LEFT = "Deliver or mark every stop as failed before finishing the route"
    CASH_NOT_HANDED_OVER = (
        "Hand the cash collected on this run to the Promoter before finishing the route"
    )
    NO_CASH_WAITING = "This run has no cash waiting for the Promoter"
    AWAITING_CASH_RETRIEVED = "Runs waiting for the Promoter's cash receipt retrieved"
    FINISHED_BY_ADMIN = "Run finished"
    START_ROUTE_FIRST = "Start the route first"
    LOCKED_WHILE_RUNNING = "This route is running; wait until the courier finishes it to change it"


class CartMessages:
    RETRIEVED = "Cart retrieved"
    ITEM_ADDED = "Item added to cart"
    ITEM_UPDATED = "Cart item updated"
    ITEM_REMOVED = "Item removed from cart"
    DEAL_REMOVED = "Deal removed from cart"
    DEAL_NOT_IN_CART = "Your cart has no items for this deal"
    BUSINESS_NOT_IN_CART = "Your cart has no products from this business"
    NOTHING_TO_CHECK_OUT_BUSINESS = "Your cart has no products from this business"
    PRODUCT_ADDED = "Product added to cart"
    PRODUCT_UPDATED = "Cart product updated"
    PRODUCT_REMOVED = "Product removed from cart"
    BUSINESS_REMOVED = "Business products removed from cart"
    PRODUCT_LINE_NOT_FOUND = "Cart product not found"
    CHECKED_OUT = "Order placed from your cart"
    CHECKED_OUT_ALL = "Orders placed from your cart"
    ITEM_NOT_FOUND = "Cart item not found"
    NOTHING_TO_CHECK_OUT = "Your cart has no items for this deal"
    QUANTITY_TOO_HIGH = "A cart line can hold at most {limit} units"
    CONFLICT = "The cart could not be saved; try again"


class UserAddressMessages:
    CREATED = "Address added"
    LIST_RETRIEVED = "Addresses retrieved"
    UPDATED = "Address updated"
    DELETED = "Address deleted"
    DEFAULT_SET = "Default address updated"
    NOT_FOUND = "Address not found"
    MAP_CENTER_RETRIEVED = "Map center retrieved"
    NO_NATIVE_PLACE = "Set your primary native place to get a map starting point"
    LOCATION_INCOMPLETE = "latitude and longitude must be provided together"
    OUTSIDE_COVERAGE = "This location is outside the areas we deliver to"
    HAS_ONGOING_ORDERS = (
        "This address is used by an ongoing order. "
        "You can delete it once the order is delivered or cancelled"
    )


class EventMessages:
    CREATED = "Event created"
    RETRIEVED = "Event retrieved"
    LIST_RETRIEVED = "Events retrieved"
    FEATURED_RETRIEVED = "Featured event retrieved"
    RELATED_RETRIEVED = "Related events retrieved"
    UPDATED = "Event updated"
    CANCELLED = "Event cancelled"
    DELETED = "Event deleted"
    FEATURED = "Event featured"
    UNFEATURED = "Event unfeatured"
    NOT_FOUND = "Event not found"
    NOT_OWNER = "You do not have permission to change this event"
    ALREADY_CANCELLED = "This event is already cancelled"
    CANCELLED_READ_ONLY = "A cancelled event can no longer be changed"
    IMAGE_ADDED = "Image added"
    IMAGE_DELETED = "Image deleted"
    IMAGE_NOT_FOUND = "Image not found"
    TOO_MANY_IMAGES = "An event can have at most {limit} images"
    TOO_MANY_CAPTIONS = "There cannot be more captions than images"
    START_IN_PAST = "The event cannot start in the past"
    END_BEFORE_START = "The event must end after it starts"
    DATE_RANGE_INVALID = "to_date cannot be before from_date"
    LOCATION_INCOMPLETE = "latitude and longitude must be provided together"
    RADIUS_REQUIRES_LOCATION = "radius_km requires latitude and longitude"


class UpdateFeedMessages:
    LIST_RETRIEVED = "Updates retrieved"


class SavedPostMessages:
    SAVED = "Post saved"
    UNSAVED = "Post unsaved"
    ALREADY_SAVED = "You have already saved this post"
    NOT_FOUND = "Saved post not found"
    LIST_RETRIEVED = "Saved posts retrieved"


class CollectionMessages:
    CREATED = "Collection created"
    RETRIEVED = "Collection retrieved"
    LIST_RETRIEVED = "Collections retrieved"
    UPDATED = "Collection updated"
    DELETED = "Collection deleted"
    NOT_FOUND = "Collection not found"
    POSTS_RETRIEVED = "Collection posts retrieved"
    POST_ADDED = "Post added to collection"
    POST_REMOVED = "Post removed from collection"
    POST_NOT_SAVED = "Save this post before adding it to a collection"
    POST_ALREADY_IN_COLLECTION = "This post is already in the collection"
    POST_NOT_IN_COLLECTION = "This post is not in the collection"


class DeviceMessages:
    REGISTERED = "Device registered for push notifications"
    REMOVED = "Device removed from push notifications"
    WEB_CONFIG_RETRIEVED = "Web push configuration retrieved"


class NotificationMessages:
    PUSH_TITLE = "Native Life"
    DIRECT_MESSAGE_PUSH_TITLE = "{sender}"
    DIRECT_MESSAGE_IMAGE_PUSH_BODY = "📷 Photo"
    DIRECT_MESSAGE_VIDEO_PUSH_BODY = "🎥 Video"
    LIST_RETRIEVED = "Notifications retrieved"
    UNREAD_COUNT_RETRIEVED = "Unread notification count retrieved"
    MARKED_READ = "Notification marked as read"
    ALL_MARKED_READ = "All notifications marked as read"
    NOT_FOUND = "Notification not found"
    UNKNOWN_ACTOR = "Someone"
    USER_FOLLOWED = "{actor} started following you"
    FOLLOW_REQUESTED = "{actor} requested to follow you"
    FOLLOW_REQUEST_ACCEPTED = "{actor} accepted your follow request"
    POST_LIKED = "{actor} liked your post"
    POST_COMMENTED = "{actor} commented on your post"
    COMMENT_LIKED = "{actor} liked your comment"
    ROLE_UPGRADE_REQUESTED = "{actor} requested the {role_name} role"
    ROLE_UPGRADE_APPROVED = "Your request for the {role_name} role was approved"
    ROLE_UPGRADE_REJECTED = "Your request for the {role_name} role was rejected"
    ROLE_UPGRADED = "An admin gave you the {role_name} role"
    ROLE_DOWNGRADED = "An admin removed your {role_name} role. Reason: {review_note}"
    CATEGORY_SUGGESTED = "{actor} suggested the category '{category_name}'"
    CATEGORY_APPROVED = "Your category '{category_name}' has been approved."
    CATEGORY_REJECTED = "Your category '{category_name}' has been rejected. Reason: {review_note}"
    BUSINESS_SUBMITTED = "{actor} submitted the business '{business_name}' for verification"
    BUSINESS_APPROVED = "Your business '{business_name}' has been verified and is now active."
    BUSINESS_REJECTED = "Your business '{business_name}' was not verified. Reason: {review_note}"
    BUSINESS_LOCATION_REQUIRED = (
        "Pin the location of your business '{business_name}' on the map. Deals cannot be "
        "submitted for it until you do."
    )
    DELIVERY_VEHICLE_SUBMITTED = "{actor} sent the vehicle '{vehicle_name}' for verification"
    DELIVERY_PARTNER_SUSPENDED = (
        "You were suspended as a Delivery Partner. Finish any delivery you already accepted; "
        "you will get no new offers. Reason: {review_note}"
    )
    DELIVERY_PARTNER_REACTIVATED = (
        "You can deliver again. Go online to receive offers. Note: {review_note}"
    )
    DELIVERY_PARTNER_AUTO_OFFLINE = (
        "You were taken offline because your location stopped updating. "
        "Go online again to receive offers."
    )
    SELLER_VERIFICATION_SUBMITTED = "{actor} sent a seller verification request"
    SELLER_VERIFICATION_APPROVED = "You are now a verified seller."
    SELLER_VERIFICATION_NEEDS_CHANGE = (
        "Your seller verification needs a change. Fix it and send it again: {review_note}"
    )
    FARM_VERIFICATION_SUBMITTED = "{actor} sent a farm fresh verification request"
    FARM_VERIFICATION_APPROVED = "Your farm is now farm fresh verified."
    FARM_VERIFICATION_NEEDS_CHANGE = (
        "Your farm fresh verification needs a change. Fix it and send it again: {review_note}"
    )
    DELIVERY_VEHICLE_VERIFIED = "Your vehicle '{vehicle_name}' has been verified."
    DELIVERY_VEHICLE_REJECTED = (
        "Your vehicle '{vehicle_name}' was not verified. Reason: {review_note}"
    )
    COMMUNITY_SUBMITTED = "{actor} submitted the community '{community_name}' for approval"
    COMMUNITY_APPROVED = "Your community '{community_name}' has been approved."
    COMMUNITY_REJECTED = (
        "Your community '{community_name}' has been rejected. Reason: {review_note}"
    )
    COMMUNITY_JOIN_REQUESTED = "{actor} requested to join '{community_name}'"
    COMMUNITY_JOIN_APPROVED = "Your request to join '{community_name}' was approved"
    COMMUNITY_JOIN_REJECTED = "Your request to join '{community_name}' was rejected"
    COMMUNITY_POST_REMOVED = (
        "Your post in '{community_name}' was removed by the owner. Reason: {review_note}"
    )
    DEAL_ACCEPTANCE_REQUESTED = "{actor} submitted the deal '{deal_name}' for your acceptance"
    DEAL_NO_ELIGIBLE_ACCEPTORS = (
        "No eligible users were found to accept your deal '{deal_name}'. "
        "It stays pending until someone eligible accepts it."
    )
    DEAL_NO_ELIGIBLE_ACCEPTORS_ADMIN = (
        "{actor} submitted the deal '{deal_name}' but no eligible users can accept it"
    )
    DEAL_PUBLICATION_ESCALATED = "No Promoter accepted the deal '{deal_name}'"
    DEAL_RETURNED_TO_DRAFT = (
        "No Promoter nearby accepted your deal '{deal_name}'. "
        "It is back in your drafts; edit it and submit it again."
    )
    DEAL_PARTICIPATION_REQUESTED = (
        "{actor} asks your business to take part in the deal '{deal_name}'"
    )
    DEAL_PARTICIPATION_ESCALATED = "No business agreed to take part in the deal '{deal_name}'"
    DEAL_PARTICIPATION_ACCEPTED = (
        "{actor}'s business is taking part in your deal '{deal_name}'. "
        "Drop your stock there; open the deal for the address."
    )
    DEAL_STOCK_RECEIVED = "{actor} received your stock for the deal '{deal_name}'"
    DEAL_READY_TO_PUBLISH = (
        "{actor}'s business is taking part in the deal '{deal_name}'. You can publish it now."
    )
    DEAL_AUTO_PUBLISHED = (
        "{actor}'s business is taking part in the deal '{deal_name}', so it is now published."
    )
    DEAL_ACCEPTANCE_CANCELLED = (
        "The deal '{deal_name}' went back to its creator's drafts, "
        "so you are no longer part of it."
    )
    DEAL_NO_BUSINESS_ACCEPTED = (
        "No business nearby agreed to take part in your deal '{deal_name}'. "
        "It is back in your drafts; edit it and submit it again."
    )
    DEAL_PUBLISHED = "{actor} accepted your deal '{deal_name}'. It is now published."
    DEAL_EXPIRED = "Your deal '{deal_name}' expired because it was not accepted in time"
    DEAL_PROMOTED_FOR_BUSINESS = "{actor} published the deal '{deal_name}' for your business"
    DEAL_REPUBLISH_REQUESTED = (
        "{actor} asks to publish the deal '{deal_name}' for your business again"
    )
    DEAL_BLOCKED = "{actor} blocked your deal '{deal_name}'"
    PLUGIN_APPROVAL_REQUESTED = "{actor} submitted '{plugin_item_name}' for your approval"
    PLUGIN_APPROVAL_APPROVED = "{actor} approved '{plugin_item_name}'"
    PLUGIN_APPROVAL_REJECTED = "{actor} did not approve '{plugin_item_name}'"
    BOOKING_REQUESTED = "{actor} requested booking {order_number} for '{plugin_item_name}'"
    BOOKING_CONFIRMED = "Your booking {order_number} for '{plugin_item_name}' was confirmed"
    BOOKING_REJECTED = "Your booking {order_number} for '{plugin_item_name}' was not accepted"
    BOOKING_CANCELLED = "Booking {order_number} for '{plugin_item_name}' was cancelled"
    BOOKING_COMPLETED = "Your booking {order_number} for '{plugin_item_name}' is complete"
    BOOKING_PAID = "{actor} paid for booking {order_number} for '{plugin_item_name}'"
    BOOKING_REFUND_PENDING = (
        "Your refund of {amount} for booking {order_number} ('{plugin_item_name}') "
        "is being processed"
    )
    BOOKING_REFUNDED = (
        "Your refund of {amount} for booking {order_number} ('{plugin_item_name}') was sent"
    )
    BOOKING_REFUND_REQUESTED = (
        "Refund of {amount} due for booking {order_number} ('{plugin_item_name}')"
    )
    BOOKING_REFUND_COMPLETED = (
        "Booking {order_number} ('{plugin_item_name}') was refunded {amount} to the customer"
    )
    COD_DUES_OWED = "You owe the platform {amount} for cash order {order_number}"
    DUES_STATEMENT = "You have {amount} in unpaid COD dues. Please pay them to the platform"
    DUES_PAID = "Your COD dues payment of {amount} was received"
    PAYOUT_PAID = "Payout {order_number} of {amount} has been sent to you"
    PARTNER_STATEMENT_PAYOUT = (
        "Delivery statement: earnings {earnings}, COD dues {dues}. Your next payout is {amount}"
    )
    PARTNER_STATEMENT_TO_PAY = (
        "Delivery statement: earnings {earnings}, COD dues {dues}. "
        "Please pay {amount} to the platform"
    )
    DEAL_REPUBLISH_APPROVED = "{actor} approved your deal '{deal_name}'. It is published again."
    DEAL_REPUBLISH_REJECTED = "{actor} rejected publishing your deal '{deal_name}' again"
    DEAL_CANCELLED = "{actor} cancelled the deal '{deal_name}' you joined"
    DEAL_HELD = "{actor} put the deal '{deal_name}' on hold."
    DEAL_HELD_FOR_REVIEW = "{actor}'s deal '{deal_name}' is waiting for your review"
    DEAL_REVIEW_PUBLISHED = "{actor} reviewed your deal '{deal_name}'. It is now published."
    DEAL_REVIEW_REJECTED = "{actor} sent your deal '{deal_name}' back to your drafts"
    DEAL_HOLD_RELEASED = (
        "{actor} released the hold on the deal '{deal_name}'. It is published again."
    )
    DEAL_ORDER_CANCELLED = (
        "Your order {order_number} was cancelled because the deal '{deal_name}' was cancelled"
    )
    DEAL_ORDER_REFUND_DUE = (
        "Your order {order_number} was cancelled because the deal '{deal_name}' was cancelled. "
        "Your online payment of {amount} will be refunded"
    )
    DEAL_ORDER_PLACED = "New order {order_number} on your deal '{deal_name}'"
    RATING_REPORTED = "A review was reported and is waiting for your decision"
    RATING_REPORT_UPHELD = "Your report on a review was accepted."
    RATING_REPORT_DISMISSED = "Your report on a review was dismissed."
    DEAL_RESUBMITTED_BY_ADMIN = "An admin submitted your deal '{deal_name}' again"
    DEAL_JOINED = "{actor} joined your deal '{deal_name}'"
    DEAL_LEFT = "{actor} left your deal '{deal_name}'"
    DELIVERY_REQUESTED = "New delivery request for order {order_number}"
    DELIVERY_ACCEPTED = "The delivery of your order {order_number} was accepted"
    DELIVERY_OFFERED = "New instant delivery: order {order_number}"
    DELIVERY_PARTNER_CANCELLED = (
        "The Delivery Partner cancelled, so your order {order_number} was cancelled"
    )
    DELIVERY_PARTNER_CANCELLED_REFUND_DUE = (
        "The Delivery Partner cancelled, so your order {order_number} was cancelled. "
        "A refund of {amount} is due"
    )
    DELIVERY_NO_PARTNER_ESCALATED = "No Delivery Partner accepted order {order_number}"
    DELIVERY_CANCELLED_REFUND_DUE = (
        "You cancelled order {order_number}. Your online payment of {amount} will be refunded"
    )
    DELIVERY_FEE_REFUND_DUE = (
        "Your order {order_number} is now self pickup. The delivery fee of {amount} "
        "will be refunded"
    )
    DELIVERY_SELF_PICKUP_CHOSEN = (
        "The buyer of order {order_number} will collect it themselves instead of delivery"
    )
    DELIVERY_CANCELLATION_ESCALATED = "A Delivery Partner cancelled order {order_number}"
    DELIVERY_PARCEL_RETURNED = (
        "The Delivery Partner brought order {order_number} back to the pickup point"
    )
    DELIVERY_PICKUP_CONFIRMED = (
        "The seller confirmed the pickup of order {order_number}. You can start the delivery"
    )
    DELIVERY_PICKED_UP = "Your order {order_number} was collected by the Delivery Partner"
    DELIVERY_STARTED = (
        "Your order {order_number} is out for delivery. Your handover OTP is {handover_otp}. "
        "Share it with the delivery person only when you have your parcel"
    )
    DELIVERY_DELIVERED = "Your order {order_number} was delivered"
    ORDER_RETURNING = (
        "Your order {order_number} couldn't be delivered and is going back to the pickup point. "
        "Once it is there you can collect it or cancel it"
    )
    ORDER_BACK_AT_PICKUP = (
        "Your order {order_number} is back at the pickup point. Collect it there or cancel it"
    )
    REPRESENTED_ORDER_BACK_AT_PICKUP = (
        "Order {order_number}, which you are receiving, is at the pickup point. "
        "Collect it there with your collection OTP"
    )
    ORDER_COLLECTED = "Your order {order_number} was collected"
    ORDER_HANDED_OVER = "{actor} handed over order {order_number} at the pickup point"
    RETURNED_ORDER_CANCELLED = (
        "Order {order_number} was cancelled after it came back to the pickup point"
    )
    RETURNED_ORDER_REFUND_DUE = (
        "Your order {order_number} was cancelled. {amount} will be refunded; "
        "the delivery fee is not refunded because the trip was made"
    )
    ORDER_REPRESENTATIVE_NAMED = "{actor} named you to receive order {order_number}"
    DELIVERY_STARTED_WITH_REPRESENTATIVE = (
        "Your order {order_number} is out for delivery. Your representative has the handover OTP"
    )
    REPRESENTED_DELIVERY_STARTED = (
        "Order {order_number}, which you are receiving, is out for delivery. Your handover OTP "
        "is {handover_otp}. Share it with the delivery person only when you have the parcel"
    )
    REPRESENTED_DELIVERY_ATTEMPT_FAILED = (
        "We couldn't deliver order {order_number} to you today. We'll try again on {delivery_date}"
    )
    REPRESENTED_DELIVERY_DELIVERED = "Order {order_number} was handed over to you"
    DELIVERY_ATTEMPT_FAILED = (
        "We couldn't deliver your order {order_number} today. We'll try again on {delivery_date}"
    )
    DELIVERY_FAILED = "Your order {order_number} couldn't be delivered and was cancelled"
    DELIVERY_FAILED_REFUND_DUE = (
        "Your order {order_number} couldn't be delivered and was cancelled. "
        "Your online payment of {amount} will be refunded"
    )
    DELIVERY_RETURNED = (
        "Order {order_number} couldn't be delivered and was cancelled. "
        "Return the parcel to the seller"
    )
    DELIVERY_STOP_ADDED = "New stop: order {order_number} on {route_name} for {delivery_date}"
    DELIVERY_INSTANT_STOP_ADDED = "Instant order {order_number} on {route_name}: deliver today"
    DELIVERY_STOP_CANCELLED = "Order {order_number} was cancelled; skip this stop"
    DELIVERY_RUN_OFFERED = "New route run: {route_name}"
    DELIVERY_RUN_ACCEPTED = "A Delivery Partner accepted today's run of {route_name}"
    DELIVERY_RUN_NOT_ACCEPTED = "No Delivery Partner accepted today's run of {route_name}"
    DELIVERY_RUN_ESCALATED = "No Delivery Partner accepted the run of {route_name}"
    DELIVERY_RUN_FINISHED_BY_ADMIN = (
        "An admin finished today's run of {route_name}; its cash is still to be handed over"
    )
    DELIVERY_ROUTE_ASSIGNED = "You're now the courier of {route_name} ({stop_count} open stops)"
    DELIVERY_ROUTE_UNASSIGNED = "{route_name} was moved to another courier"
    DELIVERY_STOP_RESCHEDULED = (
        "Order {order_number} moved to {delivery_date} after a failed attempt"
    )
    DELIVERY_CASH_RECEIVED = (
        "{actor} confirmed receiving {amount} cash from you ({collection_count} orders)"
    )
    DELIVERY_REJECTED = (
        "The promoter declined the delivery of your order {order_number}. "
        "Please choose another route."
    )
    DELIVERY_EXPIRED = (
        "Nobody accepted the delivery of your order {order_number} in time. "
        "Please request the delivery again."
    )
    DELIVERY_WAITING_FOR_PARTNER = (
        "Your order {order_number} is waiting for a Delivery Partner. We'll offer it again "
        "today when one comes online, or you can collect it yourself or cancel."
    )
    LOST_FOUND_NEARBY = "{actor} reported a {item_kind} item near you: '{item_title}'"
    LOST_FOUND_RESOLVED = "Your {item_kind} report '{item_title}' was marked as resolved by {actor}"
    LOST_FOUND_FOUND = "{actor} says they found your lost item '{item_title}'"
    LOST_FOUND_CLAIMED = "{actor} says the item you found, '{item_title}', belongs to them"
    LOST_FOUND_CLOSED = "{actor} marked the {item_kind} report '{item_title}' as resolved"
    RESPONSE_NOTE_SUFFIX = " Note: {response_note}"


class RealtimeMessages:
    AUTH_REQUIRED = "Authentication message required"
    AUTH_TIMEOUT = "Authentication timed out"
    TOKEN_EXPIRED = "Token expired"
    IDLE_TIMEOUT = "Connection idle for too long"
    TOO_MANY_CONNECTIONS = "Too many connections"
    INVALID_MESSAGE = "Invalid message"
    SERVER_SHUTDOWN = "Server shutting down"
    TOKEN_REVOKED = "Token revoked"
    SIGNED_IN_ELSEWHERE = "Signed in on another device"
    TYPING_TARGET_REQUIRED = "Send exactly one of user_id or community_id"


class LiveLocationMessages:
    NOT_YOUR_ROUTE = "You are not the courier of this route"
    ROUTE_NOT_RUNNING = "This route is not running"
    TOO_FREQUENT = "Location sent too often; wait {seconds:g} seconds between points"
    STALE = "This location is older than the last one or too old to show"
    INVALID = "Invalid location message"
    UNAVAILABLE = "Location could not be saved; send it again or use the REST endpoint"


class AIWelcomeMessages:
    GREETING = "Hi {name}! 👋"
    INTRO = "I'm your Native Assistant."
    HINT_WITH_PLACE = (
        "Ask me anything about {place} — from local businesses and events to places, "
        "notices, daily services and more."
    )
    HINT_WITHOUT_PLACE = (
        "Ask me anything about your local life — from local businesses and events to "
        "places, notices, daily services and more."
    )
    SUGGESTIONS_TITLE = "Here are some things you can ask"
    DEFAULT_AREA = "my area"
    UPDATES_TITLE = "New Updates"
    UPDATES_SUBTITLE = "Get information"
    UPDATES_PROMPT = "What's new in {area}?"
    BUSINESS_TITLE = "Find business"
    BUSINESS_SUBTITLE = "Products, services"
    BUSINESS_PROMPT = "Which local businesses are there in {area}?"
    EVENTS_TITLE = "Upcoming Events"
    EVENTS_SUBTITLE = "Festivals, programs"
    EVENTS_PROMPT = "What events are coming up in {area}?"
    COMMUNITY_TITLE = "Community Posts"
    COMMUNITY_SUBTITLE = "Discussions, groups"
    COMMUNITY_PROMPT = "What are people posting in the communities near {area}?"


class AIMessages:
    RESPONSE_GENERATED = "AI response generated"
    WELCOME_RETRIEVED = "Assistant welcome retrieved"
    PROMPT_REQUIRED = "A prompt is required"
    UNKNOWN_TOOL = "Unknown AI tool: {name}"
    INVALID_TOOL_ARGUMENTS = "Invalid arguments for AI tool: {name}"
    TOOL_EXECUTION_FAILED = "AI tool execution failed"
    USER_POSTS_FORBIDDEN = "You do not have permission to view this user's posts"
    EVENTS_FORBIDDEN = "You do not have permission to view events"
    DEAL_CREATE_FORBIDDEN = "You do not have permission to create deals"
    DRAFT_EMPTY = "There are no saved details yet"
    PROVIDER_UNAVAILABLE = "AI provider is currently unavailable"
    PROVIDER_TIMEOUT = "AI provider request timed out"
    PROVIDER_RATE_LIMITED = "AI is busy right now, please try again in a moment"
    MALFORMED_RESPONSE = "AI provider returned a malformed response"
    TOOL_ITERATION_LIMIT_EXCEEDED = (
        "AI could not produce a final answer within the allotted tool-call attempts"
    )
    AI_DISABLED_BY_USER = "AI features are disabled in your settings"
    AVATARS_RETRIEVED = "Assistant avatars retrieved"
    AVATAR_NOT_FOUND = "Assistant avatar not found"
    PROMPT_OR_AUDIO_REQUIRED = "Send either a prompt or audio_base64, not both"
    AUDIO_REQUIRES_LIVE_MODE = "audio_base64 is only accepted in live mode"
    AUDIO_FORMAT_UNSUPPORTED = "The audio format is not supported"
    SPEECH_LINK_INVALID = "The speech link is invalid or has expired"
    MP3_ENCODER_MISSING = "MP3 speech is not available on this server"
    AUDIO_EMPTY = "The audio file is empty"
    AUDIO_TOO_LARGE = "The audio file is too large"
    TRANSCRIPT_EMPTY = "No speech was detected in the audio"
    DEAL_OPTION_CONFIRM = "Yes, create it"
    DEAL_OPTION_CANCEL = "Cancel this deal"
    DEAL_OPTION_CHANGE = "I want to change something"
    DEAL_OPTION_TYPE_DEAL = "Deal"
    DEAL_OPTION_TYPE_BULK = "Bulk deal"
    DEAL_OPTION_TYPE_PROMPT = "Deal type: {name}"
    DEAL_OPTION_SELF_PICKUP = "Self pickup"
    DEAL_OPTION_INSTANT = "Instant delivery"
    DEAL_OPTION_ROUTE = "Route delivery"
    DEAL_OPTION_GROUP = "Group delivery"
    DEAL_OPTION_ALL_DELIVERY = "All of them"
    DEAL_OPTION_ALL_DELIVERY_PROMPT = "All options: {options}"
    DEAL_OPTION_DELIVERED_BY_CREATOR = "I deliver it myself"
    DEAL_OPTION_DELIVERED_BY_BUSINESS = "Stock at a local Business"
    DEAL_OPTION_DELIVERED_BY_PARTNER = "A Delivery Partner collects from me"
    DEAL_OPTION_DELIVERED_BY_PROMPT = "Who delivers: {name}"
    DEAL_CANCELLED = "Your deal was cancelled and nothing was created."
    DEAL_DRAFT_CREATED = (
        "Your draft deal “{title}” has been created. Add cover images and submit it "
        "in the app when you're ready."
    )
    DEAL_NONE_IN_PROGRESS = (
        "There is no deal in progress. Tell me what you'd like to sell to start one."
    )
    DEAL_CREATE_FAILED = "I couldn't create the deal yet: {problems}"
    DEAL_QUESTION_NAME = "What would you like to call this deal?"
    DEAL_QUESTION_TYPE = "Is this a deal or a bulk deal? Pick one below."
    DEAL_QUESTION_ITEMS = (
        "What are you selling? Tell me the item, quantity, unit, original price and deal price."
    )
    DEAL_QUESTION_STARTS_AT = "When should the deal start?"
    DEAL_QUESTION_VALID_UNTIL = "When should the deal end?"
    DEAL_QUESTION_DELIVERED_BY = "Who will deliver the orders? Pick one below."
    DEAL_QUESTION_DELIVERY = "How will buyers get it? Pick an option below."
    DEAL_QUESTION_PICKUP = "Where can buyers pick it up, or what are the delivery details?"
    DEAL_QUESTION_CONFIRM = "All details are ready. Shall I create the draft deal?"


class UserSettingsMessages:
    RETRIEVED = "Settings retrieved"
    UPDATED = "Settings updated"
    AI_RETRIEVED = "AI settings retrieved"
    AI_UPDATED = "AI settings updated"
    NOTIFICATIONS_RETRIEVED = "Notification settings retrieved"
    NOTIFICATIONS_UPDATED = "Notification settings updated"
    PRIVACY_RETRIEVED = "Privacy settings retrieved"
    PRIVACY_UPDATED = "Privacy settings updated"
    CONTENT_RETRIEVED = "Content settings retrieved"
    CONTENT_UPDATED = "Content settings updated"
    UNKNOWN_TAG_IDS = "Unknown category id(s): {ids}"
    UNKNOWN_DISTRICT_IDS = "Unknown location id(s): {ids}"


class DocsMessages:
    WEBSOCKET_DOCS_NOT_FOUND = "WebSocket API documentation not found"
    PAYMENT_DOCS_NOT_FOUND = "Payment integration guide not found"
    AI_DOCS_NOT_FOUND = "AI assistant integration guide not found"


class RelativeTimeMessages:
    JUST_NOW = "Just now"
    MINUTE_AGO = "{count} minute ago"
    MINUTES_AGO = "{count} minutes ago"
    HOUR_AGO = "{count} hour ago"
    HOURS_AGO = "{count} hours ago"
    YESTERDAY = "Yesterday"
    DAYS_AGO = "{count} days ago"
    WEEK_AGO = "{count} week ago"
    WEEKS_AGO = "{count} weeks ago"
    MONTH_AGO = "{count} month ago"
    MONTHS_AGO = "{count} months ago"
    YEAR_AGO = "{count} year ago"
    YEARS_AGO = "{count} years ago"


class ValidationMessages:
    INVALID_JSON_BODY = "Request body must be valid JSON"
    FIELD_REQUIRED = "This field is required"
    NAME_BLANK = "must not be blank"
    NAME_CONTAINS_NUMBERS = "must not contain numbers"
    NAME_MISSING_LETTER = "must contain at least one letter"
    NAME_NUMERIC_ONLY = "must not be numbers only"
    INVALID_PHONE = "must be a valid mobile number including the country code, e.g. +919876543210"
    TERMS_NOT_ACCEPTED = "must be accepted to continue"
    DATE_OF_BIRTH_IN_FUTURE = "must not be in the future"


class DirectChatMessages:
    SENT = "Message sent"
    CONVERSATIONS_RETRIEVED = "Conversations retrieved"
    HISTORY_RETRIEVED = "Messages retrieved"
    MARKED_READ = "Messages marked as read"
    CANNOT_MESSAGE_SELF = "You cannot message yourself"
    HISTORY_CURSOR_NOT_FOUND = "The before cursor is not valid"
    MESSAGES_DISABLED = "This user is not accepting messages"
    CONNECTIONS_ONLY = "This user only accepts messages from people they follow or who follow them"
    BLOCKED_BY_YOU = "You blocked this user. Unblock them to send messages"
    BLOCKED_BY_RECIPIENT = "You can't message this user because they have blocked you"
    MESSAGE_NOT_FOUND = "Message not found"
    DELETED_FOR_ME = "Message deleted for you"
    DELETED_FOR_EVERYONE = "Message deleted for everyone"
    CANNOT_DELETE_FOR_EVERYONE = "You can only delete your own messages for everyone"
    ALREADY_DELETED = "This message has already been deleted for everyone"
    MEDIA_NOT_FOUND = "Media not found"


class PresenceMessages:
    RETRIEVED = "Presence retrieved"


class UserBlockMessages:
    BLOCKED = "User blocked"
    UNBLOCKED = "User unblocked"
    LIST_RETRIEVED = "Blocked users retrieved"
    CANNOT_BLOCK_SELF = "You cannot block yourself"
    ALREADY_BLOCKED = "You have already blocked this user"
    NOT_BLOCKED = "You have not blocked this user"


class CommunityChatMessages:
    SENT = "Message sent"
    HISTORY_RETRIEVED = "Messages retrieved"
    DELETED = "Message deleted"
    NOT_FOUND = "Message not found"
    MEMBERS_ONLY = "Only active members can use this community chat"
    CANNOT_DELETE = "You can only delete your own messages unless you own the community"
    REPLY_NOT_FOUND = "The message you are replying to was not found in this community"


class CommunityTimelineMessages:
    RETRIEVED = "Community timeline retrieved"
    INVALID_CURSOR = "The before cursor is not valid"


class PollMessages:
    CREATED = "Poll created"
    LIST_RETRIEVED = "Polls retrieved"
    VOTED = "Your vote was recorded"
    VOTE_REMOVED = "Your vote was removed"
    RETRIEVED = "Poll retrieved"
    NOT_A_POLL = "This post is not a poll"
    NOT_FOUND = "Poll not found"
    DUPLICATE_OPTIONS = "Poll options must be different from each other"
    DUPLICATE_OPTION_IDS = "Each option can only be chosen once"
    OPTIONS_REQUIRED = "Polls need at least two options"
    POLL_REQUIRES_COMMUNITY = "Polls can only be created inside a community"
    POLL_OWNER_ONLY = "Only the community owner can create polls"
    POLL_DETAILS_FORBIDDEN = "Poll fields are only allowed for poll posts"
    ENDS_AT_IN_PAST = "The poll end time must be in the future"
    CLOSED = "This poll has ended"
    MEMBERS_ONLY = "Only active community members can vote"
    UNKNOWN_OPTION = "One or more options do not belong to this poll"
    SINGLE_CHOICE_ONLY = "This poll allows only one choice"
    NOT_VOTED = "You have not voted in this poll"


class HttpMessages:
    ENDPOINT_NOT_FOUND = "The requested endpoint was not found. Check the URL and its ids."
    METHOD_NOT_ALLOWED = "This HTTP method is not allowed for this endpoint"
    REQUEST_FAILED = "Request failed"


class HealthMessages:
    SERVICE_HEALTHY = "Service is healthy"
    DATABASE_HEALTHY = "Database is healthy"
    DATABASE_UNAVAILABLE = "Database is unavailable"


class AadhaarDocumentMessages:
    UPLOADED = "Aadhaar document uploaded"
    RETRIEVED = "Aadhaar document retrieved"
    NOT_FOUND = "You have not uploaded your Aadhaar document"
    FILE_NOT_FOUND = "Aadhaar file not found"
    FILES_REQUIRED = "Upload at least one Aadhaar image"
    TOO_MANY_FILES = "You can upload at most {limit} Aadhaar images"
    UPLOAD_CONFLICT = "Another upload of your Aadhaar document is in progress. Please try again."


class StorageMessages:
    INVALID_IMAGE_TYPE = "Image must be JPEG, PNG, or WebP"
    IMAGE_TOO_LARGE = "Image must be 5MB or smaller"
    PLUGIN_IMAGE_TOO_LARGE = "Image must be {limit_mb}MB or smaller"
    PLUGIN_INVALID_VIDEO_TYPE = "Video must be an MP4 file"
    PLUGIN_VIDEO_TOO_LARGE = "Video must be {limit_mb}MB or smaller"
    INVALID_VIDEO_TYPE = "Video must be MP4, MOV, or WebM"
    INVALID_CHAT_MEDIA_TYPE = (
        "Attachment must be a JPEG, PNG, or WebP image or an MP4, MOV, or WebM video"
    )
    VIDEO_TOO_LARGE = "Video must be 100MB or smaller"
    INVALID_DOCUMENT_TYPE = "Document must be a JPEG, PNG, WebP, or PDF file"
    DOCUMENT_TOO_LARGE = "Document must be 10MB or smaller"
    INVALID_PROOF_TYPE = "Delivery proof must be a JPEG, PNG, or WebP image"
    PROOF_TOO_LARGE = "Delivery proof must be 10MB or smaller"


class RoleUpgradeRequestMessages:
    SUBMITTED = "Role upgrade request submitted"
    RETRIEVED = "Role upgrade request retrieved"
    LIST_RETRIEVED = "Role upgrade requests retrieved"
    REQUESTABLE_ROLES_RETRIEVED = "Requestable roles retrieved"
    DOCUMENT_ADDED = "Document added to role upgrade request"
    APPROVED = "Role upgrade request approved"
    REJECTED = "Role upgrade request rejected"
    NOT_FOUND = "Role upgrade request not found"
    DOCUMENT_NOT_FOUND = "Document not found"
    UNKNOWN_ROLE = "Requested role does not exist"
    RESTRICTED_ROLE = "This role cannot be requested through self-service upgrade"
    DUPLICATE_PENDING_REQUEST = "You already have a pending request for this role"
    REQUEST_NOT_PENDING = "This request has already been reviewed"
    STALE_REQUEST = "The user no longer holds the role in this request"
    CANNOT_REVIEW_OWN_REQUEST = "You cannot review your own request"


class PopularPlaceMessages:
    LIST_RETRIEVED = "Popular places retrieved"
    RETRIEVED = "Popular place retrieved"
    CREATED = "Popular place created"
    UPDATED = "Popular place updated"
    DELETED = "Popular place deleted"
    NOT_FOUND = "Popular place not found"
    ALREADY_EXISTS = "This native place is already a popular place"
    LOCATION_INCOMPLETE = "latitude and longitude must be provided together"


class NativePlaceMessages:
    SEARCH_RETRIEVED = "Native places retrieved"
    LIST_RETRIEVED = "Your native places retrieved"
    BOUNDARY_RETRIEVED = "Native place boundary retrieved"
    BOUNDARIES_RETRIEVED = "Your native place boundaries retrieved"
    CURRENT_LOCATION_RESOLVED = "Native place for your location retrieved"
    PRIMARY_SET = "Primary native place updated"
    SECONDARY_SET = "Secondary native place updated"
    SECONDARY_REMOVED = "Secondary native place removed"
    VILLAGE_NOT_FOUND = "Native place not found"
    LOCATION_NOT_FOUND = "No native place found for these coordinates"
    DISTRICT_NOT_FOUND = "District not found"
    PRIMARY_REQUIRED = "Choose a primary native place first"
    SAME_AS_PRIMARY = "Your secondary native place must differ from your primary"
    SAME_AS_SECONDARY = "Your primary native place must differ from your secondary"
    NO_SECONDARY = "You have not chosen a secondary native place"
    SECONDARY_NOT_ELIGIBLE = (
        "A secondary native place is only available when there are no businesses or posts "
        "near your primary native place"
    )
    SECONDARY_ELIGIBLE_NOTE = (
        "No businesses or posts were found near your primary native place, "
        "so you can add a secondary native place"
    )
    SECONDARY_INELIGIBLE_NOTE = (
        "Businesses or posts were found near your primary native place, "
        "so a secondary native place is not available"
    )
    SUGGESTED = "Native place suggestion submitted for review"
    PENDING_LIST_RETRIEVED = "Pending native place suggestions retrieved"
    APPROVED = "Native place suggestion approved"
    REJECTED = "Native place suggestion rejected"
    SUGGESTION_NOT_FOUND = "Native place suggestion not found"
    NOT_PENDING = "Only pending suggestions can be approved or rejected"
    UPDATED = "Native place updated"
    NOTHING_TO_UPDATE = "Provide a tag name or an image to update"
    ADMIN_CREATED = "Native admin created"
    ADMIN_REMOVED = "Native admin removed"
    ADMIN_ALREADY_ASSIGNED = "This native place already has a native admin"
    NO_ADMIN = "This native place has no native admin"
    ADMIN_ROLE_MISSING = "Native Admin role is not configured"


class AccountRoleMessages:
    LIST_RETRIEVED = "Account roles retrieved"
    RETRIEVED = "Account role retrieved"
    SELECTED = "Account role selected"
    VERIFICATION_SUBMITTED = "Account role verification submitted"
    VERIFICATION_RETRIEVED = "Verification status retrieved"
    VERIFICATION_DOCUMENT_UPDATED = "Verification document uploaded. It is now under review"
    NOT_SELECTABLE = "This role cannot be selected as an account role"
    PARTNER_JOB_ACTIVE = "Finish your active delivery or run before you change your role"
    SELECTION_UNAVAILABLE = "Account role selection is not available for this account"
    NO_ACCOUNT_ROLE = "This account has no account role"
    ROLE_ALREADY_SELECTED = (
        "This role is already selected. Attach documents to its verification request instead"
    )
    VERIFICATION_NOT_REQUIRED = "Your account role does not require verification"
    ALREADY_VERIFIED = "Your account role is already verified"
    DOCUMENT_NOT_APPLICABLE = "A document can only be attached to a role that requires verification"
    DOCUMENT_REQUIRED = "Attach a document, or one file per document key as documents[<key>]"
    DOCUMENT_FIELDS_MIXED = "Send either document or documents[<key>] fields, not both"
    UNKNOWN_DOCUMENT = "This role does not ask for a document with the key {key}"
    TOO_MANY_FILES = "{label}: attach at most {max_files} file(s)"
    INVALID_DOCUMENT_FORMAT = "{label}: the file must be one of {formats}"
    DOCUMENT_TOO_LARGE = "{label}: each file must be at most {max_size_mb} MB"
    REQUIRED_DOCUMENTS_MISSING = "Attach the required documents: {labels}"


class RoleDocumentMessages:
    LIST_RETRIEVED = "Role documents retrieved"
    CREATED = "Role document added"
    UPDATED = "Role document updated"
    DELETED = "Role document removed"
    NOT_FOUND = "Role document not found"
    ROLE_NOT_FOUND = "Role not found"
    ROLE_NOT_VERIFIABLE = "Documents can only be set for roles that need verification"
    KEY_ALREADY_USED = "This role already has a document with this key"
    KEY_INVALID = (
        "The key must start with a letter and use only lowercase letters, digits and underscores"
    )
    FORMATS_DUPLICATED = "List each format once"


class VerificationDocumentMessages:
    LIST_RETRIEVED = "Verification documents retrieved"
    CREATED = "Verification document added"
    UPDATED = "Verification document updated"
    DELETED = "Verification document removed"
    NOT_FOUND = "Verification document not found"
    KEY_ALREADY_USED = "This verification already has a document with this key"
    UNKNOWN_DOCUMENT = "This verification does not ask for a document with the key '{key}'"
    TOO_MANY_FILES = "{label}: you can add up to {max_files} file(s)"


class GeographyMessages:
    IMPORTED = "Geography imported successfully"
    INVALID_FILE_TYPE = "Uploaded file must be a ZIP archive"
    FILE_TOO_LARGE = "Uploaded file exceeds the maximum allowed size"
    INVALID_ZIP = "Uploaded file is not a valid ZIP archive"
    UNSAFE_ZIP_ENTRY = "ZIP archive contains an unsafe file path"
    ZIP_TOO_LARGE_UNCOMPRESSED = "ZIP archive is too large when uncompressed"
    NO_SHAPEFILES = "No shapefile layers were found in the archive"
    LAYERS_NOT_IDENTIFIED = (
        "Could not identify the {levels} layer(s) with sufficient confidence, and no "
        "village layer can derive them. Detected layers: {report}"
    )
    AMBIGUOUS_LAYER = "Multiple layers qualify as the {level} layer ({layers}); refusing to guess"
    LAYER_SUMMARY = (
        "{name} ({geometry}, {count} records, CRS {crs}, fields: {fields}; "
        "sample: {sample}) -> {reason}"
    )
    LAYER_SUMMARY_UNREADABLE = "{name} -> {reason}"
    LAYER_REASON_UNREADABLE = "could not be read as a shapefile"
    LAYER_REASON_NOT_POLYGON = "geometry type {geometry} is not polygonal"
    LAYER_REASON_EMPTY = "contains no records"
    LAYER_REASON_VILLAGE_SOURCE = (
        "village-level layer ({fields}) that can derive state, district and taluk boundaries"
    )
    LAYER_REASON_VILLAGE_INCOMPLETE = (
        "village-level layer ({fields}) that lacks {missing}, so boundaries cannot be derived"
    )
    LAYER_REASON_NO_ADMIN_FIELDS = "has no recognised administrative fields"
    LAYER_REASON_INCOMPLETE_FIELDS = "looks like a {level} layer but lacks {fields}"
    LAYER_REASON_CODES_NOT_UNIQUE = (
        "{field} values are blank or repeated, so it is not one record per {level}"
    )
    LAYER_REASON_NAME_CONFLICT = "named as a {named_level} layer but its fields indicate {level}"
    LAYER_REASON_CANDIDATE = "identified as {level} layer"
    MISSING_PRJ = "Layer '{layer}' is missing its .prj projection file"
    INVALID_PRJ = "Layer '{layer}' has a .prj projection file that could not be parsed"
    NULL_REQUIRED_VALUE = "Layer '{layer}' has a blank value for required field '{field}'"
    INVALID_STATE_LGD = "State LGD code '{actual}' in layer '{layer}' is not in the state layer"
    UNEXPECTED_STATE_RECORD_COUNT = "Expected exactly one state record, found {count}"
    DUPLICATE_DISTRICT_LGD = "Duplicate district LGD code found: {code}"
    DUPLICATE_TALUK_LGD = "Duplicate taluk LGD code found: {code}"
    STATES_RETRIEVED = "States retrieved"
    DISTRICTS_RETRIEVED = "Districts retrieved"
    TALUKS_RETRIEVED = "Taluks retrieved"
    VILLAGES_RETRIEVED = "Villages retrieved"
    TALUK_NOT_FOUND = "Taluk not found"
    STATE_NOT_FOUND = "State not found"
    DISTRICT_NOT_FOUND = "District not found"
    ORPHAN_TALUK_DISTRICT = "Taluk '{name}' references unknown district LGD code: {code}"
    INVALID_GEOMETRY = "Layer '{layer}' contains an invalid geometry for record {identifier}"
    AMBIGUOUS_PARENT_CODE = (
        "{level} LGD code {code} is assigned to more than one {parent_level}: {parents}"
    )
    INVALID_DERIVED_GEOMETRY = "Derived {level} boundary for LGD code {code} is not a valid polygon"
    GEOMETRY_OUT_OF_RANGE = (
        "Layer '{layer}' record {identifier} falls outside EPSG:4326 bounds after "
        "reprojection; check the layer's .prj file"
    )
    LOCATION_RESOLVED = "Location resolved"
    LOCATION_NOT_FOUND = "No matching state, district, or taluk found for the given coordinates"
    ADDRESS_SUGGESTIONS_RETRIEVED = "Address suggestions retrieved"
    LOCATION_ADDRESS_RESOLVED = "Address resolved"
    DISTRICT_CREATED = "District created"
    TALUK_CREATED = "Taluk created"
    VILLAGE_CREATED = "Village created"
    POINT_OUTSIDE_PARENT = "The given coordinates fall outside the selected {parent}"
    AREA_ALREADY_COVERED = "The given coordinates already belong to the existing {level} '{name}'"
    LGD_CODE_TAKEN = "LGD code '{code}' is already in use"


class CommunityMessages:
    EDIT_BLOCKED = (
        "This community was blocked after repeated rejections and can no longer be edited"
    )
    RECOMMENDED_RETRIEVED = "Recommended communities retrieved"
    NATIVE_PLACE_REQUIRED = "Set your primary native place before creating a community"
    MARKED_READ = "Community marked as read"
    CREATED = "Community submitted for approval"
    RETRIEVED = "Community retrieved"
    LIST_RETRIEVED = "Communities retrieved"
    MINE_RETRIEVED = "Your communities retrieved"
    UPDATED = "Community updated"
    RESUBMITTED = "Community resubmitted for approval"
    PENDING_LIST_RETRIEVED = "Pending communities retrieved"
    APPROVED = "Community approved"
    REJECTED = "Community rejected"
    NOT_FOUND = "Community not found"
    NOT_PENDING = "This community has already been reviewed"
    NOT_PUBLISHED = "This community is not published"
    NOT_OWNER = "Only the community owner can do this"
    ROLE_NOT_VERIFIED = "Only a Club / Community account can create a community"
    OWNER_ROLE_NOT_APPROVED = (
        "The owner's Club / Community role request is not approved yet. "
        "Approve the role upgrade request first, then review this community"
    )
    PENDING_EXISTS = "You already have a community waiting for approval"
    DUPLICATE_NAME = "A community with this name already exists"
    MAX_MEMBERS_BELOW_COUNT = "Maximum members cannot be lower than the current member count"
    JOINED = "You joined the community"
    JOIN_REQUESTED = "Join request sent to the community owner"
    LEFT = "You left the community"
    JOIN_REQUEST_CANCELLED = "Join request cancelled"
    ALREADY_MEMBER = "You are already a member of this community"
    ALREADY_REQUESTED = "You already have a pending request for this community"
    BLOCKED = "You cannot join this community"
    FULL = "This community has reached its member limit"
    OWNER_CANNOT_LEAVE = "The community owner cannot leave the community"
    NOT_A_MEMBER = "You are not a member of this community"
    MEMBERS_RETRIEVED = "Community members retrieved"
    REQUESTS_RETRIEVED = "Join requests retrieved"
    MY_REQUESTS_RETRIEVED = "Your join requests retrieved"
    REQUEST_NOT_FOUND = "Join request not found"
    REQUEST_APPROVED = "Join request approved"
    REQUEST_REJECTED = "Join request rejected"
    MEMBER_NOT_FOUND = "Member not found"
    MEMBER_REMOVED = "Member removed"
    MEMBER_BLOCKED = "Member blocked"
    MEMBER_UNBLOCKED = "Member unblocked"
    CANNOT_MODERATE_OWNER = "The community owner cannot be removed or blocked"
    NOT_BLOCKED = "This user is not blocked"
    POSTS_RETRIEVED = "Community posts retrieved"
    POST_REMOVED = "Post removed from the community"
    POST_NOT_FOUND = "Post not found in this community"
    POSTING_NOT_ALLOWED = "Only active members of a published community can post here"


class PluginMessages:
    BOOKING_PROVIDER_DUPLICATE = "A plugin can register only one booking provider"
    LIST_RETRIEVED = "Plugins retrieved"
    RETRIEVED = "Plugin retrieved"
    LOAD_REPORT_RETRIEVED = "Plugin load report retrieved"
    ENABLED = "Plugin enabled"
    DISABLED = "Plugin disabled"
    NOT_FOUND = "Plugin not found"
    NOT_AVAILABLE = "This feature is not available"
    RESTART_REQUIRED = (
        "This plugin was updated; the application must be restarted before it can serve requests"
    )
    NOT_LOADED = (
        "Plugin code is not loaded by this application process; apply it and restart the "
        "application"
    )
    DEPENDENCY_NOT_ENABLED = "Enable the required plugin '{dependency}' first"
    HAS_ENABLED_DEPENDENTS = "Disable the plugins that depend on it first: {dependents}"

    MANIFEST_UNREADABLE = "Could not read the plugin manifest: {error}"
    MANIFEST_INVALID = "Invalid plugin manifest: {errors}"
    INVALID_KEY = (
        "Plugin key must be 3-30 characters of lowercase letters, digits or single underscores, "
        "starting with a letter"
    )
    INVALID_VERSION = "'{value}' is not a semantic version (MAJOR.MINOR.PATCH)"
    INVALID_VERSION_RANGE = "'{value}' is not a valid version range such as '>=1.0,<2.0'"
    INVALID_ROLE_SCOPE = "Plugins may only target the '{role_scope}' role"
    INVALID_API_PREFIX = "api.prefix must be '{expected}'"
    INVALID_API_TAG = "api.tag must start with '{prefix}'"
    INVALID_TABLE_PREFIX = "database.table_prefix must be '{expected}'"
    INVALID_PERMISSION_NAME = (
        "Permission '{name}' must look like 'plugin.{key}.<resource>.<action>' "
        "(at most {max_length} characters)"
    )
    INVALID_IDENTIFIER = "'{value}' is not a valid lowercase Python identifier or module path"
    ENTRYPOINT_IN_EXCLUDED_PACKAGE = "entrypoint.module must not be inside '{package}'"
    INVALID_SLUG = "'{value}' is not a valid slug (lowercase letters, digits and single hyphens)"
    INVALID_CATEGORY_SLUG = "Category slug '{slug}' must start with '{prefix}'"
    UNKNOWN_CATEGORY_PARENT = (
        "Category '{slug}' has parent '{parent}', which is neither '{root}' nor declared earlier"
    )
    DUPLICATE_CATEGORY_SLUG = "Category slug '{slug}' is declared more than once"
    DUPLICATE_DEPENDENCY = "Dependency '{key}' is declared more than once"
    SELF_DEPENDENCY = "A plugin cannot depend on itself"
    MIGRATIONS_DIRECTORY_MISSING = (
        "The manifest enables migrations but the plugin has no 'migrations' directory"
    )
    SEEDERS_DIRECTORY_MISSING = (
        "The manifest enables seeders but the plugin has no 'seeders' directory"
    )
    INVALID_SCRIPT_FILENAME = (
        "'{path}' must be named NNNN_description.py (four digits, lowercase letters, digits and "
        "underscores)"
    )
    SCRIPT_ENTRYPOINT_MISSING = "'{path}' must define a callable named '{name}'"
    UNKNOWN_APPLIED_MIGRATION = (
        "Migration '{revision}' is recorded as applied but is missing from the plugin; "
        "downgrades are not supported"
    )
    MIGRATION_FAILED = "Migration '{name}' failed: {error}"
    SEEDER_FAILED = "Seeder '{name}' failed: {error}"
    PACKAGE_UNKNOWN_KEY = "No plugin found with key '{key}'"
    PACKAGE_CREATED = "Packaged {key} {version} into {path}"
    PACKAGE_UNSAFE_MEMBER = "The archive contains an unsafe entry '{name}'"
    PACKAGE_TOO_LARGE = "The archive exceeds the allowed size or number of files"
    PACKAGE_UNREADABLE = "The archive is not a readable ZIP file: {error}"
    PACKAGE_CHECKSUM_MISSING = "The archive has no {name} entry"
    PACKAGE_CHECKSUM_MISMATCH = "The archive contents do not match its {name} entry"
    PACKAGE_ALREADY_INSTALLED = (
        "A plugin with key '{key}' already exists at {path}; use --replace to overwrite it"
    )
    PACKAGE_KEY_ELSEWHERE = "Plugin key '{key}' is already provided by {path}"
    PACKAGE_EXTRACTED = "Extracted {key} {version} to {path}"
    PACKAGE_MANIFEST_MISSING = "The package has no plugin.toml at its root"
    PACKAGE_REQUIRED_FILE_MISSING = "The package is missing the required file '{path}'"
    PACKAGE_ALREADY_REGISTERED = (
        "A plugin with key '{key}' is already registered; imports never overwrite an existing "
        "plugin"
    )
    INSTALLED = "Plugin installed; it has not been enabled"
    IMPORTED_INSTALLED = "Plugin package imported and installed; it has not been enabled"
    UNINSTALLED = "Plugin uninstalled"
    UPGRADED = "Plugin package applied; restart the application to run the new version"
    UNINSTALL_ENABLED = "Disable the plugin before uninstalling it"
    UNINSTALL_HAS_DEPENDENTS = "Plugins that depend on this plugin are installed: {dependents}"
    UNINSTALL_BACKUP_FAILED = (
        "The plugin files were not removed because backing them up failed: {error}"
    )
    INVALID_ROOT_DECLARATION = (
        "Category '{slug}' is the {business_type} root and must be declared with parent '{parent}'"
    )
    UPGRADE_NOT_INSTALLED = (
        "Plugin '{key}' is not installed; import the package instead of upgrading"
    )
    UPGRADE_NOT_NEWER = (
        "Package version {package} is not newer than the installed version {installed}"
    )
    UPGRADE_NEXT_STEP = (
        "Restart the application; requests return 503 until the new version is loaded"
    )
    IMPORT_NOT_ZIP = "Upload a plugin package with a .zip file name"
    IMPORT_TOO_LARGE = "The uploaded package exceeds the {limit_mb} MB limit"
    IMPORT_EMPTY = "The uploaded package is empty"
    NOT_IMPORTED = "No imported plugin with key '{key}' was found in the plugins directory"
    DEPENDENCY_NOT_LOADED = "Required dependency '{dependency}' is not loaded in this process"
    INSTALLED_LOADED = "Plugin installed and loaded; enable it to start serving requests"
    INSTALLED_RESTART = (
        "Plugin installed but could not be loaded into the running application ({reason}); "
        "restart the application before enabling it"
    )

    DUPLICATE_KEY = "Plugin key '{key}' is declared by more than one plugin directory"
    INCOMPATIBLE_CORE_API = (
        "Plugin requires core API {required}; this application provides {provided}"
    )
    MISSING_DEPENDENCY = "Required plugin '{dependency}' is not available"
    INCOMPATIBLE_DEPENDENCY = "Plugin '{dependency}' {version} does not satisfy '{required}'"
    DEPENDENCY_CYCLE = "Dependency cycle detected between: {keys}"
    DEPENDENCY_FAILED = "Required plugin '{dependency}' failed to load"
    DEPENDENCY_NOT_APPLIED = "Required plugin '{dependency}' is not applied at a compatible version"

    FORBIDDEN_IMPORT = (
        "{file}:{line} imports '{module}'; plugins may only import the standard library, "
        "installed packages, their own modules and app.plugins.sdk"
    )
    FORBIDDEN_TESTS_IMPORT = (
        "{file}:{line} imports from the plugin's tests package, which is not loaded in production"
    )
    FORBIDDEN_UNVERIFIED_IMPORT = (
        "{file}:{line} imports from '{directory}', which is excluded from the plugin's verified "
        "contents"
    )
    NESTED_PLUGIN_ROOT = "Plugin directory is inside another plugin directory: {parent}"
    INVALID_UI_PATH = (
        "'{value}' must be a relative path inside the plugin without hidden, cache, test or "
        "build-tool directories"
    )
    UI_ENTRY_MISSING = "{section} entry '{entry}' was not found inside the plugin directory"
    FORBIDDEN_BACKREF = (
        "{file}:{line} uses backref; plugin models must not add attributes to core models"
    )
    SOURCE_SYNTAX_ERROR = "{file}:{line}: {error}"
    PACKAGE_INIT_MISSING = "Plugin directory has no __init__.py"
    IMPORT_FAILED = "Importing the plugin failed: {error}"
    ENTRYPOINT_INVALID = "Entrypoint '{module}.{function}' was not found or is not callable"
    REGISTER_FAILED = "register() failed: {error}"
    CONTEXT_CLOSED = "The plugin context no longer accepts registrations"
    AI_TOOL_NAME_INVALID = "AI tool '{name}' must be named '{prefix}' followed by a name"
    AI_TOOL_DUPLICATE = "AI tool '{name}' is registered twice"
    DEAL_COMMERCE_DUPLICATE = "A plugin can register only one deal commerce provider"
    ROUTE_TAGS_FORBIDDEN = "Plugin routes must not declare their own OpenAPI tags"
    ROUTER_LIFECYCLE_FORBIDDEN = (
        "Plugin routers must not declare on_startup, on_shutdown or lifespan handlers"
    )
    FOREIGN_BUSINESS_PLUGIN_KEY = (
        "Route '{path}' checks business access for plugin '{key}'; a plugin may only check its "
        "own key"
    )
    BUSINESS_DEPENDENCY_OUTSIDE_SCOPE = (
        "Route '{path}' uses require_business_plugin but has no business_id path parameter"
    )
    BUSINESS_ID_NOT_IN_PATH = (
        "Route '{path}' takes business_id as a {location} parameter; business_id is only "
        "allowed as a path parameter"
    )
    UNSUPPORTED_ROUTE_TYPE = (
        "Route '{path}' is a {kind}; plugins may only declare standard FastAPI HTTP routes and "
        "must register each APIRouter with ctx.include_router (no websockets, mounts, plain "
        "Starlette routes, custom route classes or nested include_router)"
    )
    FORBIDDEN_DEPENDENCY_OVERRIDES = (
        "{file}:{line} uses dependency_overrides; plugins must not replace FastAPI dependencies"
    )
    SYMLINK_FORBIDDEN = "'{path}' is a symlink; plugin directories must not contain symlinks"
    STRAY_BYTECODE = (
        "'{path}' is compiled Python outside __pycache__; plugins must ship source files only"
    )
    OPENAPI_GENERATION_FAILED = "Generating the plugin's OpenAPI schema failed: {error}"
    MODELS_NOT_REGISTERED = "Model base '{name}' is defined but not passed to ctx.register_models()"
    MODEL_BASE_NOT_ISOLATED = (
        "Plugin models must use their own DeclarativeBase with a separate MetaData"
    )
    TABLE_PREFIX_VIOLATION = "Table '{table}' must start with '{prefix}'"
    MAPPER_CONFIGURATION_FAILED = "Model configuration failed: {error}"

    NOT_APPLIED = "Present on disk but not applied; run: python -m app.plugins.cli apply"
    VERSION_NOT_APPLIED = (
        "Version {version} on disk differs from applied version {applied}; apply it and restart"
    )
    CHANGED_SINCE_APPLY = (
        "Files changed since version {version} was applied; bump the version and apply again"
    )
    REGISTRY_UNAVAILABLE = "The plugin registry could not be read; no plugins were loaded"

    DOWNGRADE_REJECTED = "Version {version} is lower than the installed version {installed}"
    CONTENT_CHANGED_WITHOUT_VERSION = (
        "Version {version} is already installed with different contents; bump the version"
    )
    SMOKE_LOAD_FAILED = "Smoke load in a separate process failed: {error}"
    SMOKE_LOAD_TIMED_OUT = (
        "Smoke load in a separate process did not finish within {seconds} seconds"
    )
    DATABASE_ERROR = "A database error occurred while applying the plugin"
    UNKNOWN_PLUGIN_KEYS = "No plugin found with key(s): {keys}"

    INVALID_CAPABILITY_PATH = (
        "Capability path '{path}' must start with '/' and may only use the {{business_id}} "
        "placeholder"
    )
    UNKNOWN_CAPABILITY_PERMISSION = (
        "Capability '{key}' uses permission '{permission}', which the plugin does not declare"
    )
    DUPLICATE_CAPABILITY_KEY = "Capability key '{key}' is declared more than once"
    CATEGORY_PARENT_UNUSABLE = (
        "Category '{slug}' cannot be placed under '{parent}' because it is not published and active"
    )
    CATEGORY_NOT_PUBLISHED = "Category '{slug}' already exists but is {status}; resolve it first"
    CATEGORY_OUTSIDE_SUBTREE = (
        "Category '{slug}' already exists outside the '{root}' category tree; resolve it first"
    )
    CATEGORY_NAME_CONFLICT = (
        "A category named '{name}' already exists under '{parent}' with slug '{existing}'; "
        "resolve it first"
    )


class BusinessPluginMessages:
    CAPABILITIES_RETRIEVED = "Business capabilities retrieved"
    AVAILABLE_RETRIEVED = "Available plugins retrieved"
    ENABLED = "Plugin enabled for this business"
    DISABLED = "Plugin disabled for this business"
    ROLE_NOT_VERIFIED = (
        "Your Business / Service Provider role must be approved before you can manage plugins"
    )
    INCOMPATIBLE = "This plugin is not available for this business's category"
    NOT_ENABLED_FOR_BUSINESS = "This plugin is not enabled for this business"
    ENABLE_CONFLICT = "The plugin's state for this business changed during the request; try again"
    ENABLE_TARGET_REMOVED = (
        "The business or plugin was removed while the plugin was being enabled; reload and try "
        "again"
    )


class EarningMessages:
    LIST_RETRIEVED = "Earnings retrieved"
    SUMMARY_RETRIEVED = "Earnings summary retrieved"
    FEE_PERCENT_INVALID = (
        "{key} must be a percentage from {minimum} to {maximum} with at most two decimals"
    )
    DATE_RANGE_INVALID = "date_from must be on or before date_to"
    COMMISSION_SHARES_INVALID = (
        "commission_shares must be JSON with super_admin, native_admin and promoter "
        "percentages that add up to 100"
    )
    COMMISSION_SHARES_TOTAL_INVALID = (
        "commission_shares are shares of the commission and must add up to 100, but they add "
        'up to {total}. Example: {{"super_admin": "50", "native_admin": "30", '
        '"promoter": "20"}}'
    )
    PAYOUT_FREQUENCY_INVALID = "payout_frequency must be weekly or monthly"


class PayoutMessages:
    DUE_RETRIEVED = "Payouts due retrieved"
    LIST_RETRIEVED = "Payouts retrieved"
    RETRIEVED = "Payout retrieved"
    CREATED = "Payout created"
    BULK_CREATED = "Payouts created"
    PAID = "Payout marked as paid"
    SENT = "Payout sent through RazorpayX"
    CANCELLED = "Payout cancelled"
    NOT_FOUND = "Payout not found"
    NOTHING_DUE = "Nothing is due for this payee"
    NOT_DRAFT = "Only draft payouts can be paid, sent or cancelled"
    PAYEE_INVALID = "A business payout needs business_id; other payouts need user_id"
    NO_ACCOUNT = "The payee has not added payout bank details"
    RAZORPAYX_DISABLED = "RazorpayX payouts are not configured"
    RAZORPAYX_FAILED = "RazorpayX rejected the payout"
    WEBHOOK_INVALID = "Invalid RazorpayX webhook signature"
    WEBHOOK_PROCESSED = "Webhook processed"


class PayoutAccountMessages:
    RETRIEVED = "Payout account retrieved"
    SAVED = "Payout account saved"
    NOT_FOUND = "No payout account added yet"
    ENCRYPTION_DISABLED = "Payout accounts are not configured on this server"
    DETAILS_REQUIRED = "Add a bank account with IFSC, or a UPI ID"


class SellerVerificationMessages:
    RETRIEVED = "Seller verification retrieved"
    SAVED = "Seller details saved"
    DOCUMENT_ADDED = "Document added"
    DOCUMENT_DELETED = "Document deleted"
    DOCUMENT_NOT_FOUND = "Document not found"
    SUBMITTED = "Sent for verification"
    INCOMPLETE = "Add these before sending for verification: {items}"
    ALREADY_PENDING = "Your seller verification is being reviewed and cannot be changed now"
    ALREADY_APPROVED = "You are already a verified seller"
    NOT_REQUIRED = "You are a verified Promoter; seller verification is not needed"


class FarmVerificationMessages:
    RETRIEVED = "Farm fresh verification retrieved"
    SAVED = "Farm location saved"
    FILE_ADDED = "File added"
    FILE_DELETED = "File deleted"
    FILE_NOT_FOUND = "File not found"
    SUBMITTED = "Sent for farm fresh verification"
    LOCATION_INCOMPLETE = "Send both the latitude and the longitude of the farm"
    INCOMPLETE = "Add these before sending for farm fresh verification: {items}"
    ALREADY_PENDING = "Your farm fresh verification is being reviewed and cannot be changed now"
    ALREADY_APPROVED = "Your farm is already verified"


class VerificationReviewMessages:
    LIST_RETRIEVED = "Verification requests retrieved"
    RETRIEVED = "Verification request retrieved"
    APPROVED = "Verification approved"
    CHANGE_REQUESTED = "Change requested from the seller"
    NOT_FOUND = "Verification request not found"
    FILE_NOT_FOUND = "File not found"
    NOT_PENDING = "This verification request is not waiting for review"
    CANNOT_REVIEW_OWN = "You cannot review your own verification request"
    JURISDICTION_NOT_SET = "No native place is assigned to you to review sellers"


class DuesMessages:
    RETRIEVED = "COD dues retrieved"
    LINK_CREATED = "Payment link created for your COD dues"
    NOTHING_OWED = "You have no COD dues to pay"
    EARNINGS_COVER_DUES = "Your earnings cover your COD dues; they are netted at your next payout"
    LIST_RETRIEVED = "COD dues retrieved"
    PAYMENTS_RETRIEVED = "COD dues payments retrieved"
    LINK_DESCRIPTION = "COD dues ({amount})"


class DashboardMessages:
    SUMMARY_RETRIEVED = "Dashboard summary retrieved"
    OPERATIONS_RETRIEVED = "Dashboard operations retrieved"


class ActivityLogMessages:
    LIST_RETRIEVED = "Activity logs retrieved"
    DATE_RANGE_INVALID = "date_from must be on or before date_to"


class ParticipationRequestMessages:
    LIST_RETRIEVED = "Participation requests retrieved"
    ACCEPTED = "Your business is taking part in this deal"
    DECLINED = "Participation request declined"
    NOT_FOUND = "Your business has not been asked to take part in this deal"
    BUSINESS_NOT_ACTIVE = "The business must be active to take part in this deal"
    DEAL_ENDED = "This deal has already ended"


class ParticipatingDealMessages:
    LIST_RETRIEVED = "Participating deals retrieved"
    STOCK_RECEIVED = "Stock marked as received"
    NOT_FOUND = "Your business is not taking part in this deal"
    STOCK_ALREADY_RECEIVED = "The stock for this deal was already marked as received"
    STOCK_NOT_EXPECTED = "This deal is no longer open, so no stock is expected"


class OfferMessages:
    NOT_OPEN = "This request is no longer open"
    ALREADY_PENDING = "A request is already waiting for an answer"


class EscalationMessages:
    LIST_RETRIEVED = "Escalations retrieved"
    RETRIEVED = "Escalation retrieved"
    CANDIDATES_RETRIEVED = "Eligible candidates retrieved"
    SEARCH_RESTARTED = "The search has started again"
    STILL_UNANSWERED = "Nobody could be asked; the escalation is still waiting"
    CLOSED = "Escalation closed"
    NOT_FOUND = "Escalation not found"
    ALREADY_RESOLVED = "This escalation is already resolved"
    ALREADY_SEARCHING = "A search is already running; wait for an answer"
    NOT_RETRYABLE = "This can no longer be retried; close the escalation with a note"
    NOBODY_ELIGIBLE = "Nobody is eligible right now; try again later"
    CANDIDATE_NOT_ELIGIBLE = "This candidate is no longer eligible; refresh the list"


class RatingMessages:
    NOT_FOUND = "Rating not found"
    LIST_RETRIEVED = "Ratings retrieved"
    CREATED = "Thanks for your rating"
    REASON_REQUIRED = "Give a reason for a low rating"
    ORDER_NOT_RATEABLE = "Only delivered orders or failed deliveries can be rated"
    DEAL_NOT_RATEABLE_AFTER_FAILURE = "The deal cannot be rated after a failed delivery"
    ONLY_LOW_AFTER_FAILURE = "Only a low rating can be given after a failed delivery"
    SUBJECT_NOT_ON_ORDER = "There is nothing of this type to rate on this order"
    SELF_RATING = "You cannot rate yourself"
    ALREADY_RATED = "You have already rated this for this order"
    BOOKING_NOT_RATEABLE = "Only completed bookings can be rated"
    BOOKING_ALREADY_RATED = "You have already rated this booking"
    NO_COMMENT = "This rating has no text to hide"
    ALREADY_INVALID = "This rating is already marked invalid"


class RatingReportMessages:
    RECEIVED_RETRIEVED = "Reviews you received retrieved"
    REPORTED = "Review reported; an admin will check it"
    LIST_RETRIEVED = "Reported reviews retrieved"
    RETRIEVED = "Reported review retrieved"
    UPHELD = "Report accepted"
    DISMISSED = "Report dismissed"
    NOT_FOUND = "Reported review not found"
    ALREADY_REPORTED = "You have already reported this review"
    ALREADY_RESOLVED = "This report is already resolved"
    OWN_REVIEW = "Another admin must decide on a review you wrote or reported"
    ACTION_REQUIRED = "Choose to hide the text, mark the review invalid, or both"


class PromoterLocationMessages:
    RETRIEVED = "Saved location retrieved"
    SAVED = "Saved location updated"
    PROMOTER_ONLY = "Only a verified Promoter can set a saved location"


class RoleManagementMessages:
    LIST_RETRIEVED = "Users retrieved"
    UPGRADED = "Role upgraded"
    DOWNGRADED = "Role downgraded"
    USER_NOT_FOUND = "User not found"
    OWN_ROLE = "You cannot change your own role"
    ADMIN_ROLE_PROTECTED = "Admin roles cannot be changed here"
    ROLE_NOT_UPGRADABLE = "This role cannot be given from here"
    ROLE_OUT_OF_SCOPE = "You cannot manage this role"
    ALREADY_HAS_ROLE = "Downgrade this user to Individual User before giving another role"
    NOTHING_TO_DOWNGRADE = "This user is already an Individual User"
    PARTNER_DOWNGRADE_FORBIDDEN = "Only a Super Admin can downgrade a Delivery Partner"
    OPEN_PARTNER_JOB = "This Delivery Partner has an active delivery or run; try again when done"
    OPEN_ROUTE_ORDERS = "This Promoter has route orders in progress; try again when they are done"
    DEAL_IN_REVIEW = "This Promoter has a deal in review; publish or release it first"
    ACTIVE_BUSINESS_ORDERS = "This business owner has active orders; try again when they are done"
    REQUEST_CLOSED_BY_ADMIN = "The role was changed by an admin"
