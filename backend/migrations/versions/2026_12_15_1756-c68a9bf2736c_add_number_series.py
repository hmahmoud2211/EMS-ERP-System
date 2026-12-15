"""Number documents by series, such as each journal's entries (P2-09, D-095).

Revision ID: c68a9bf2736c
Revises: cd11181f30e2
Create Date: 2026-12-15 17:56:23.738731+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "c68a9bf2736c"
down_revision: str | Sequence[str] | None = "cd11181f30e2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _allow_tokens(tokens: str) -> None:
    op.drop_constraint(op.f("ck_document_sequences_prefix_format"), "document_sequences")
    op.create_check_constraint(
        op.f("ck_document_sequences_prefix_format"),
        "document_sequences",
        rf"prefix ~ '^([A-Za-z0-9_./-]|\{{({tokens})\}})*$'",
    )


def upgrade() -> None:
    op.add_column(
        "document_sequence_counters",
        sa.Column("series", sa.String(length=20), server_default="", nullable=False),
    )
    op.drop_constraint(
        op.f("uq_document_sequence_counters_organization_id_document__599f"),
        "document_sequence_counters",
        type_="unique",
    )
    op.create_unique_constraint(
        op.f("uq_document_sequence_counters_organization_id_document_type_series_period"),
        "document_sequence_counters",
        ["organization_id", "document_type", "series", "period"],
    )
    op.create_check_constraint(
        op.f("ck_document_sequence_counters_series_format"),
        "document_sequence_counters",
        "series ~ '^([A-Z0-9][A-Z0-9._-]*)?$'",
    )
    _allow_tokens("YYYY|YY|MM|FY|SERIES")


def downgrade() -> None:
    """The formats and counters of types numbered by series go: nothing before this has any."""
    op.execute("DELETE FROM document_sequences WHERE position('{SERIES}' in prefix) > 0")
    op.execute("DELETE FROM document_sequence_counters WHERE series <> ''")
    _allow_tokens("YYYY|YY|MM|FY")
    op.drop_constraint(
        op.f("ck_document_sequence_counters_series_format"), "document_sequence_counters"
    )
    op.drop_constraint(
        op.f("uq_document_sequence_counters_organization_id_document_type_series_period"),
        "document_sequence_counters",
        type_="unique",
    )
    op.create_unique_constraint(
        op.f("uq_document_sequence_counters_organization_id_document__599f"),
        "document_sequence_counters",
        ["organization_id", "document_type", "period"],
        postgresql_nulls_not_distinct=False,
    )
    op.drop_column("document_sequence_counters", "series")
