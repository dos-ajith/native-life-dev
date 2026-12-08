"""rename delivery team role to delivery partner

Revision ID: e1c5b7a9d3f6
Revises: d4a9f6b2e8c1
Create Date: 2026-12-08 20:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "e1c5b7a9d3f6"
down_revision: str | Sequence[str] | None = "d4a9f6b2e8c1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE user_has_roles
        SET verified_at = assigned_at
        WHERE verified_at IS NULL
          AND role_id = (SELECT id FROM roles WHERE slug = 'delivery-team')
        """
    )
    op.execute(
        """
        UPDATE users
        SET account_role_selected_at = created_at
        WHERE account_role_selected_at IS NULL
          AND id IN (
            SELECT user_has_roles.user_id
            FROM user_has_roles
            JOIN roles ON roles.id = user_has_roles.role_id
            WHERE roles.slug = 'delivery-team'
          )
        """
    )
    op.execute(
        "UPDATE roles SET slug = 'delivery-partner', name = 'Delivery Partner' "
        "WHERE slug = 'delivery-team'"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE roles SET slug = 'delivery-team', name = 'Delivery Team' "
        "WHERE slug = 'delivery-partner'"
    )
