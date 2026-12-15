"""Add request types, dynamic forms, and generic requests (P2-04, D-090).

Delegations and instances may name a request type. Seeds the three new permissions with their
template grants (PERMISSIONS §5.1), and widens `approvals.workflows.view` to the whole approval
configuration. The data is a snapshot: it never imports application code.

Revision ID: 70dfac3c174f
Revises: ae26094b66ff
Create Date: 2026-12-15 10:26:23.358121+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "70dfac3c174f"
down_revision: str | Sequence[str] | None = "ae26094b66ff"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ORG = "organization"
# code: (resource, action, English, Arabic, {template: data scope}). None is scoped.
_PERMISSIONS = {
    "approvals.requests.create": (
        "requests",
        "create",
        "Raise your own requests of the organization's request types, and follow them",
        "تقديم طلباتك من أنواع الطلبات في المؤسسة ومتابعتها",
        {"super_admin": "all", "employee": ORG},
    ),
    "approvals.request_types.manage": (
        "request_types",
        "manage",
        "Create and change request types: their form, workflow, and place in the catalog",
        "إنشاء أنواع الطلبات وتعديلها: نموذجها ومسار اعتمادها وترتيبها في الدليل",
        {"super_admin": "all"},
    ),
    "approvals.forms.manage": (
        "forms",
        "manage",
        "Create and change request forms, and publish their versions",
        "إنشاء نماذج الطلبات وتعديلها ونشر إصداراتها",
        {"super_admin": "all"},
    ),
}
# approvals.workflows.view: (English, Arabic), before and after.
_VIEW_BEFORE = (
    "View approval workflows, with their versions and steps",
    "عرض مسارات الاعتماد مع إصداراتها وخطواتها",
)
_VIEW_AFTER = (
    "View the approval configuration: workflows with their versions and steps, request types,"
    " and forms",
    "عرض إعدادات الاعتماد: مسارات الاعتماد مع إصداراتها وخطواتها، وأنواع الطلبات، والنماذج",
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


def _describe(texts: tuple[str, str]) -> None:
    statement = (
        _permissions.update()
        .where(_permissions.c.code == "approvals.workflows.view")
        .values(description_en=texts[0], description_ar=texts[1])
    )
    op.execute(statement)


def _seed() -> None:
    templates = sa.text("SELECT code, id FROM roles WHERE organization_id IS NULL")
    roles: dict[str, uuid.UUID] = {row.code: row.id for row in op.get_bind().execute(templates)}
    permissions = []
    grants = []
    for code, (resource, action, english, arabic, held_by) in _PERMISSIONS.items():
        permission_id = uuid.uuid7()
        permissions.append(
            {
                "id": permission_id,
                "code": code,
                "module_id": "approvals",
                "resource": resource,
                "action": action,
                "description_en": english,
                "description_ar": arabic,
                "is_sensitive": False,
                "scope_applicable": False,
            }
        )
        grants += [
            {"role_id": roles[role], "permission_id": permission_id, "data_scope": scope}
            for role, scope in held_by.items()
        ]
    op.bulk_insert(_permissions, permissions)
    op.bulk_insert(_role_permissions, grants)
    _describe(_VIEW_AFTER)


def upgrade() -> None:
    op.create_table(
        "form_definitions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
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
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "code ~ '^[a-z][a-z0-9_]{1,59}$'", name=op.f("ck_form_definitions_code_format")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_form_definitions_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_form_definitions_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_form_definitions_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_form_definitions_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_form_definitions")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_form_definitions_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_form_definitions_organization_id_id")
        ),
    )
    op.create_table(
        "form_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("form_definition_id", sa.Uuid(), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column(
            "schema",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default='{"sections": []}',
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_by_id", sa.Uuid(), nullable=True),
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
            "(status = 'draft') = (published_at IS NULL)",
            name=op.f("ck_form_versions_published_at_matches"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'retired')", name=op.f("ck_form_versions_status")
        ),
        sa.CheckConstraint("version_no >= 1", name=op.f("ck_form_versions_version_no_positive")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_form_versions_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "form_definition_id"],
            ["form_definitions.organization_id", "form_definitions.id"],
            name=op.f("fk_form_versions_organization_id_form_definition_id_form_definitions"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_form_versions_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["published_by_id"], ["users.id"], name=op.f("fk_form_versions_published_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_form_versions_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_form_versions")),
        sa.UniqueConstraint(
            "form_definition_id",
            "version_no",
            name=op.f("uq_form_versions_form_definition_id_version_no"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_form_versions_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_form_versions_organization_id_form_definition_id"),
        "form_versions",
        ["organization_id", "form_definition_id"],
        unique=False,
    )
    op.create_index(
        "uq_form_versions_draft",
        "form_versions",
        ["form_definition_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "uq_form_versions_published",
        "form_versions",
        ["form_definition_id"],
        unique=True,
        postgresql_where=sa.text("status = 'published'"),
    )
    op.create_table(
        "request_types",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("description_en", sa.Text(), nullable=True),
        sa.Column("description_ar", sa.Text(), nullable=True),
        sa.Column("entity_type", sa.String(length=100), nullable=False),
        sa.Column("form_definition_id", sa.Uuid(), nullable=True),
        sa.Column("workflow_definition_id", sa.Uuid(), nullable=False),
        sa.Column("icon", sa.String(length=60), nullable=True),
        sa.Column("display_order", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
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
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "(entity_type = 'approvals.generic_request') = (form_definition_id IS NOT NULL)",
            name=op.f("ck_request_types_form_for_generic_requests"),
        ),
        sa.CheckConstraint(
            "code ~ '^[a-z][a-z0-9_]{1,59}$'", name=op.f("ck_request_types_code_format")
        ),
        sa.CheckConstraint(
            "entity_type ~ '^[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*$'",
            name=op.f("ck_request_types_entity_type_format"),
        ),
        sa.CheckConstraint(
            "icon ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_request_types_icon_format")
        ),
        sa.CheckConstraint(
            "char_length(description_en) <= 1000 AND char_length(description_ar) <= 1000",
            name=op.f("ck_request_types_description_length"),
        ),
        sa.CheckConstraint(
            "display_order BETWEEN 0 AND 999", name=op.f("ck_request_types_display_order_range")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_request_types_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_request_types_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "form_definition_id"],
            ["form_definitions.organization_id", "form_definitions.id"],
            name=op.f("fk_request_types_organization_id_form_definition_id_form_definitions"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_definition_id"],
            ["workflow_definitions.organization_id", "workflow_definitions.id"],
            name=op.f(
                "fk_request_types_organization_id_workflow_definition_id_workflow_definitions"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_request_types_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_request_types_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_request_types")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_request_types_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_request_types_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_request_types_organization_id_form_definition_id"),
        "request_types",
        ["organization_id", "form_definition_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_request_types_organization_id_workflow_definition_id"),
        "request_types",
        ["organization_id", "workflow_definition_id"],
        unique=False,
    )
    op.create_table(
        "generic_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("request_type_id", sa.Uuid(), nullable=False),
        sa.Column("form_version_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=True),
        sa.Column("requester_user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "values", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column("amount", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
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
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "(status = 'draft') = (number IS NULL)",
            name=op.f("ck_generic_requests_number_once_submitted"),
        ),
        sa.CheckConstraint(
            "(status = 'draft') = (submitted_at IS NULL)",
            name=op.f("ck_generic_requests_submitted_at_matches"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'returned', 'approved', 'rejected', 'cancelled')",
            name=op.f("ck_generic_requests_status"),
        ),
        sa.CheckConstraint(
            "(amount IS NULL) = (currency_code IS NULL)",
            name=op.f("ck_generic_requests_amount_has_currency"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_generic_requests_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_generic_requests_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "form_version_id"],
            ["form_versions.organization_id", "form_versions.id"],
            name=op.f("fk_generic_requests_organization_id_form_version_id_form_versions"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "request_type_id"],
            ["request_types.organization_id", "request_types.id"],
            name=op.f("fk_generic_requests_organization_id_request_type_id_request_types"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_generic_requests_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["requester_user_id"],
            ["users.id"],
            name=op.f("fk_generic_requests_requester_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_generic_requests_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_generic_requests")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_generic_requests_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_generic_requests_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_generic_requests_organization_id_request_type_id"),
        "generic_requests",
        ["organization_id", "request_type_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_generic_requests_organization_id_requester_user_id_status"),
        "generic_requests",
        ["organization_id", "requester_user_id", "status"],
        unique=False,
    )
    op.add_column("approval_delegations", sa.Column("request_type_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_approval_delegations_organization_id_request_type_id_request_types"),
        "approval_delegations",
        "request_types",
        ["organization_id", "request_type_id"],
        ["organization_id", "id"],
    )
    op.add_column("workflow_instances", sa.Column("request_type_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_workflow_instances_organization_id_request_type_id_request_types"),
        "workflow_instances",
        "request_types",
        ["organization_id", "request_type_id"],
        ["organization_id", "id"],
    )
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    for statement in (
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))",
        f"DELETE FROM permissions WHERE code IN ({codes})",
    ):
        op.execute(statement)
    _describe(_VIEW_BEFORE)
    op.drop_constraint(
        op.f("fk_workflow_instances_organization_id_request_type_id_request_types"),
        "workflow_instances",
        type_="foreignkey",
    )
    op.drop_column("workflow_instances", "request_type_id")
    op.drop_constraint(
        op.f("fk_approval_delegations_organization_id_request_type_id_request_types"),
        "approval_delegations",
        type_="foreignkey",
    )
    op.drop_column("approval_delegations", "request_type_id")
    op.drop_index(
        op.f("ix_generic_requests_organization_id_requester_user_id_status"),
        table_name="generic_requests",
    )
    op.drop_index(
        op.f("ix_generic_requests_organization_id_request_type_id"), table_name="generic_requests"
    )
    op.drop_table("generic_requests")
    op.drop_index(
        op.f("ix_request_types_organization_id_workflow_definition_id"), table_name="request_types"
    )
    op.drop_index(
        op.f("ix_request_types_organization_id_form_definition_id"), table_name="request_types"
    )
    op.drop_table("request_types")
    op.drop_index(
        "uq_form_versions_published",
        table_name="form_versions",
        postgresql_where=sa.text("status = 'published'"),
    )
    op.drop_index(
        "uq_form_versions_draft",
        table_name="form_versions",
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.drop_index(
        op.f("ix_form_versions_organization_id_form_definition_id"), table_name="form_versions"
    )
    op.drop_table("form_versions")
    op.drop_table("form_definitions")
