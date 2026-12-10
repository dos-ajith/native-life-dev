from app.core.permissions import RoleSlug
from app.models.user import User


def is_verified_promoter(user: User) -> bool:
    return any(role.slug == RoleSlug.PROMOTER for role in user.approved_roles)


def is_delivery_partner(user: User) -> bool:
    return any(role.slug == RoleSlug.DELIVERY_PARTNER for role in user.approved_roles)
