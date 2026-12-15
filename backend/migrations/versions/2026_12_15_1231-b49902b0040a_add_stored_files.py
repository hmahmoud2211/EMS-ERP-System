"""Add stored files, their downloads, and the security events for refused files (D-092).

Revision ID: b49902b0040a
Revises: 2d903e021f52
Create Date: 2026-12-15 12:31:40.054344+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b49902b0040a"
down_revision: str | Sequence[str] | None = "2d903e021f52"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_EVENT_TYPES = (
    "token_reuse",
    "account_locked",
    "account_unlocked",
    "account_suspended",
    "account_reactivated",
    "sessions_revoked",
    "password_changed",
    "password_reset",
    "mfa_enabled",
    "mfa_disabled",
    "mfa_reset",
    "mfa_recovery_codes_regenerated",
    "mfa_recovery_code_used",
    "role_changed",
    "role_assigned",
    "role_revoked",
    "hash_chain_break",
)
_NEW_EVENT_TYPES = ("file_rejected", "malware_detected")


def _event_type_check(values: tuple[str, ...], *, keep_rows: bool = False) -> None:
    op.drop_constraint(op.f("ck_security_events_event_type"), "security_events", type_="check")
    allowed = ", ".join(f"'{value}'" for value in values)
    op.create_check_constraint(
        op.f("ck_security_events_event_type"),
        "security_events",
        f"event_type IN ({allowed})",
        postgresql_not_valid=keep_rows,
    )


def upgrade() -> None:
    op.create_table(
        "stored_files",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("uploaded_by_id", sa.Uuid(), nullable=False),
        sa.Column("purpose", sa.String(length=60), nullable=False),
        sa.Column("file_name", sa.String(length=200), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=True),
        sa.Column("status", sa.String(length=12), server_default="uploading", nullable=False),
        sa.Column("rejection", sa.String(length=10), nullable=True),
        sa.Column("entity_type", sa.String(length=100), nullable=True),
        sa.Column("entity_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(status = 'rejected') = (rejection IS NOT NULL)",
            name=op.f("ck_stored_files_rejection_status"),
        ),
        sa.CheckConstraint(
            "rejection IN ('size', 'type', 'macros', 'image', 'malware')",
            name=op.f("ck_stored_files_rejection"),
        ),
        sa.CheckConstraint(
            "status IN ('uploading', 'pending_scan', 'available', 'rejected', 'released')",
            name=op.f("ck_stored_files_status"),
        ),
        sa.CheckConstraint(
            "status NOT IN ('pending_scan', 'available') OR sha256 IS NOT NULL",
            name=op.f("ck_stored_files_inspected"),
        ),
        sa.CheckConstraint(
            "(entity_type IS NULL) = (entity_id IS NULL)", name=op.f("ck_stored_files_entity_pair")
        ),
        sa.CheckConstraint("size_bytes > 0", name=op.f("ck_stored_files_size_positive")),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_stored_files_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_id"], ["users.id"], name=op.f("fk_stored_files_uploaded_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stored_files")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_stored_files_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_stored_files_organization_id_entity_type_entity_id"),
        "stored_files",
        ["organization_id", "entity_type", "entity_id"],
        unique=False,
    )
    op.create_index(
        "ix_stored_files_scan",
        "stored_files",
        ["id"],
        unique=False,
        postgresql_where=sa.text("status = 'pending_scan'"),
    )
    op.create_index(
        "ix_stored_files_unattached",
        "stored_files",
        ["created_at"],
        unique=False,
        postgresql_where=sa.text("entity_id IS NULL"),
    )
    op.create_table(
        "file_downloads",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "file_id"],
            ["stored_files.organization_id", "stored_files.id"],
            name=op.f("fk_file_downloads_organization_id_file_id_stored_files"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_file_downloads_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_file_downloads_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_file_downloads")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_file_downloads_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_file_downloads_organization_id_file_id_occurred_at"),
        "file_downloads",
        ["organization_id", "file_id", "occurred_at"],
        unique=False,
    )
    _event_type_check(_EVENT_TYPES + _NEW_EVENT_TYPES)


def downgrade() -> None:
    # Security events are never deleted, so rows of the newer types stay.
    _event_type_check(_EVENT_TYPES, keep_rows=True)
    op.drop_index(
        op.f("ix_file_downloads_organization_id_file_id_occurred_at"), table_name="file_downloads"
    )
    op.drop_table("file_downloads")
    op.drop_index(
        "ix_stored_files_unattached",
        table_name="stored_files",
        postgresql_where=sa.text("entity_id IS NULL"),
    )
    op.drop_index(
        "ix_stored_files_scan",
        table_name="stored_files",
        postgresql_where=sa.text("status = 'pending_scan'"),
    )
    op.drop_index(
        op.f("ix_stored_files_organization_id_entity_type_entity_id"), table_name="stored_files"
    )
    op.drop_table("stored_files")
