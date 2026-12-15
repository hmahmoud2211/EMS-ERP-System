"""add the theme preference to users

The app's appearance (light, dark, system), kept with the account so it follows the user to a new
device (D-083). Null until the user chooses.

Revision ID: f6fa5ffd8bdb
Revises: ed8691d0f36f
Create Date: 2026-12-15 03:02:55.890785+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "f6fa5ffd8bdb"
down_revision: str | Sequence[str] | None = "ed8691d0f36f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("theme_preference", sa.String(length=10), nullable=True))
    op.create_check_constraint(
        op.f("ck_users_theme_preference"),
        "users",
        "theme_preference IN ('light', 'dark', 'system')",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_users_theme_preference"), "users", type_="check")
    op.drop_column("users", "theme_preference")
