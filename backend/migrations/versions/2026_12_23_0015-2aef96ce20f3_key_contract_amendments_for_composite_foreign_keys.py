"""Key contract amendments by (organization_id, id), like every tenant table (D-054)

Revision ID: 2aef96ce20f3
Revises: 0f7f18c8b946
Create Date: 2026-12-23 00:15:42.320421+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "2aef96ce20f3"
down_revision: str | Sequence[str] | None = "0f7f18c8b946"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_unique_constraint(
        op.f("uq_contract_amendments_organization_id_id"),
        "contract_amendments",
        ["organization_id", "id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("uq_contract_amendments_organization_id_id"), "contract_amendments", type_="unique"
    )
