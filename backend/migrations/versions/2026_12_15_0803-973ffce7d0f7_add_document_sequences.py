"""Add document sequences: each organization's number formats and counters (P2-02, D-088).

The types themselves are declared in code. A counter row is locked by the transaction that takes
a number from it, so numbers are never skipped.

Seeds `settings.sequences.manage` with its template grants (PERMISSIONS §5.1), and adds document
numbering to the description of `settings.view`. The data is a snapshot: it never imports
application code.

Revision ID: 973ffce7d0f7
Revises: 86ebabd59924
Create Date: 2026-12-15 08:03:34.912020+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "973ffce7d0f7"
down_revision: str | Sequence[str] | None = "86ebabd59924"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CODE = "settings.sequences.manage"
_DESCRIPTION = (
    "Change the organization's document number formats and set the next number",
    "تغيير صيغ ترقيم مستندات الجهة وتحديد الرقم التالي",
)
_GRANTS = {"super_admin": "all", "it_admin": "organization"}
# settings.view: (before, after), in English and Arabic.
_VIEW_DESCRIPTIONS = (
    (
        "View the organization's settings: modules, feature flags, password policy, and branding",
        "View the organization's settings: modules, feature flags, password policy, branding, and"
        " document numbering",
    ),
    (
        "عرض إعدادات الجهة: الوحدات وخيارات الميزات وسياسة كلمات المرور والهوية البصرية",
        "عرض إعدادات الجهة: الوحدات وخيارات الميزات وسياسة كلمات المرور والهوية البصرية وترقيم"
        " المستندات",
    ),
)

_permissions = sa.table(
    "permissions",
    sa.column("id", sa.Uuid),
    sa.column("code", sa.String),
    sa.column("module_id", sa.String),
    sa.column("resource", sa.String),
    sa.column("action", sa.String),
    sa.column("description_en", sa.Text),
    sa.column("description_ar", sa.Text),
    sa.column("is_sensitive", sa.Boolean),
    sa.column("scope_applicable", sa.Boolean),
)
_role_permissions = sa.table(
    "role_permissions",
    sa.column("role_id", sa.Uuid),
    sa.column("permission_id", sa.Uuid),
    sa.column("data_scope", sa.String),
)


def _describe_view(index: int) -> None:
    (en_before, en_after), (ar_before, ar_after) = _VIEW_DESCRIPTIONS
    english, arabic = (en_before, ar_before) if index == 0 else (en_after, ar_after)
    op.execute(
        sa.text(
            "UPDATE permissions SET description_en = :en, description_ar = :ar"
            " WHERE code = 'settings.view'"
        ).bindparams(en=english, ar=arabic)
    )


def _seed() -> None:
    permission_id = uuid.uuid7()
    op.bulk_insert(
        _permissions,
        [
            {
                "id": permission_id,
                "code": _CODE,
                "module_id": "settings",
                "resource": "sequences",
                "action": "manage",
                "description_en": _DESCRIPTION[0],
                "description_ar": _DESCRIPTION[1],
                "is_sensitive": False,
                "scope_applicable": True,
            }
        ],
    )
    templates = sa.text("SELECT code, id FROM roles WHERE organization_id IS NULL")
    roles: dict[str, uuid.UUID] = {row.code: row.id for row in op.get_bind().execute(templates)}
    grants = [
        {"role_id": roles[role], "permission_id": permission_id, "data_scope": scope}
        for role, scope in _GRANTS.items()
    ]
    op.bulk_insert(_role_permissions, grants)
    _describe_view(1)


def upgrade() -> None:
    op.create_table(
        "document_sequence_counters",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("document_type", sa.String(length=100), nullable=False),
        sa.Column("period", sa.String(length=10), nullable=False),
        sa.Column("last_value", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "document_type ~ '^[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*$'",
            name=op.f("ck_document_sequence_counters_document_type_format"),
        ),
        sa.CheckConstraint(
            "period ~ '^(all|[0-9]{4}|FY[0-9]{4})$'",
            name=op.f("ck_document_sequence_counters_period_format"),
        ),
        sa.CheckConstraint(
            "last_value >= 0", name=op.f("ck_document_sequence_counters_last_value_not_negative")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_document_sequence_counters_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_sequence_counters")),
        sa.UniqueConstraint(
            "organization_id",
            "document_type",
            "period",
            name=op.f("uq_document_sequence_counters_organization_id_document_type_period"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_document_sequence_counters_organization_id_id")
        ),
    )
    op.create_table(
        "document_sequences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("document_type", sa.String(length=100), nullable=False),
        sa.Column("prefix", sa.String(length=30), nullable=False),
        sa.Column("padding", sa.SmallInteger(), nullable=False),
        sa.Column("reset_policy", sa.String(length=20), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("updated_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "document_type ~ '^[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*$'",
            name=op.f("ck_document_sequences_document_type_format"),
        ),
        sa.CheckConstraint(
            "prefix ~ '^([A-Za-z0-9_./-]|\\{(YYYY|YY|MM|FY)\\})*$'",
            name=op.f("ck_document_sequences_prefix_format"),
        ),
        sa.CheckConstraint(
            "reset_policy IN ('never', 'yearly', 'fiscal_year')",
            name=op.f("ck_document_sequences_reset_policy"),
        ),
        sa.CheckConstraint(
            "padding BETWEEN 1 AND 12", name=op.f("ck_document_sequences_padding_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_document_sequences_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_document_sequences_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_document_sequences_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_sequences")),
        sa.UniqueConstraint(
            "organization_id",
            "document_type",
            name=op.f("uq_document_sequences_organization_id_document_type"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_document_sequences_organization_id_id")
        ),
    )
    _seed()


def downgrade() -> None:
    _describe_view(0)
    for statement in (
        "DELETE FROM role_permissions WHERE permission_id IN"
        " (SELECT id FROM permissions WHERE code = :code)",
        "DELETE FROM permissions WHERE code = :code",
    ):
        op.execute(sa.text(statement).bindparams(code=_CODE))
    op.drop_table("document_sequences")
    op.drop_table("document_sequence_counters")
