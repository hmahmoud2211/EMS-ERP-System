"""add employee services and announcements

Revision ID: fb7f090700d3
Revises: 3f16b5ede9e3
Create Date: 2026-12-17 02:26:45.093938+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "fb7f090700d3"
down_revision: str | Sequence[str] | None = "3f16b5ede9e3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "employee_services.view": (
        "View what employees asked departments for",
        "عرض ما طلبه الموظفون من الأقسام",
    ),
    "employee_services.requests.fulfil": (
        "Do what employees asked for, or decline it",
        "تنفيذ ما طلبه الموظفون أو الاعتذار عنه",
    ),
    "employee_services.catalogue.manage": (
        "Set up the services employees can ask for",
        "إعداد الخدمات التي يمكن للموظفين طلبها",
    ),
    "communication.announcements.view": (
        "Read announcements",
        "قراءة الإعلانات",
    ),
    "communication.announcements.publish": (
        "Write, publish, and withdraw announcements",
        "كتابة الإعلانات ونشرها وسحبها",
    ),
}
_SERVICES = tuple(code for code in _PERMISSIONS if code.startswith("employee_services."))
_FULFILS = ("employee_services.view", "employee_services.requests.fulfil")
_READ = ("communication.announcements.view",)
_PUBLISH = ("communication.announcements.publish",)
# Every internal template reads announcements. The permission has no data scope of its own.
_READERS = (
    *(("super_admin", "all", _READ), ("ceo", "all", _READ), ("auditor", "all", _READ)),
    *(
        (template, "organization", _READ)
        for template in (
            *("general_manager", "department_manager", "hr_manager", "hr_officer"),
            *("finance_manager", "accountant", "sales_manager", "sales_engineer"),
            *("project_manager", "project_engineer", "site_engineer", "procurement_manager"),
            *("purchasing_officer", "warehouse_manager", "warehouse_keeper"),
            *("maintenance_engineer", "it_admin", "employee"),
        )
    ),
)
# Whoever does what a department is asked for sees that department's requests, not others'.
_GRANTS = (
    ("super_admin", "all", _SERVICES),
    ("auditor", "all", ("employee_services.view",)),
    ("hr_manager", "organization", _SERVICES),
    ("hr_officer", "department", _FULFILS),
    ("it_admin", "department", _FULFILS),
    ("super_admin", "all", _PUBLISH),
    ("ceo", "all", _PUBLISH),
    ("general_manager", "organization", _PUBLISH),
    ("hr_manager", "organization", _PUBLISH),
    ("department_manager", "department", _PUBLISH),
    *_READERS,
)

_permissions = sa.table(
    "permissions",
    sa.column("id", sa.Uuid),
    sa.column("code", sa.String),
    sa.column("module_id", sa.String),
    sa.column("resource", sa.String),
    sa.column("action", sa.String),
    sa.column("description_en", sa.String),
    sa.column("description_ar", sa.String),
    sa.column("is_sensitive", sa.Boolean),
    sa.column("scope_applicable", sa.Boolean),
)
_role_permissions = sa.table(
    "role_permissions",
    sa.column("role_id", sa.Uuid),
    sa.column("permission_id", sa.Uuid),
    sa.column("data_scope", sa.String),
)


def _seed() -> None:
    templates = sa.text("SELECT code, id FROM roles WHERE organization_id IS NULL")
    roles: dict[str, uuid.UUID] = {row.code: row.id for row in op.get_bind().execute(templates)}
    ids = {code: uuid.uuid7() for code in _PERMISSIONS}
    rows = []
    for code, (english, arabic) in _PERMISSIONS.items():
        module_id, *middle, action = code.split(".")
        rows.append(
            {
                "id": ids[code],
                "code": code,
                "module_id": module_id,
                "resource": middle[0] if middle else None,
                "action": action,
                "description_en": english,
                "description_ar": arabic,
                "is_sensitive": False,
                "scope_applicable": code != "communication.announcements.view",
            }
        )
    op.bulk_insert(_permissions, rows)
    op.bulk_insert(
        _role_permissions,
        [
            {"role_id": roles[template], "permission_id": ids[code], "data_scope": scope}
            for template, scope, codes in _GRANTS
            for code in codes
        ],
    )


def upgrade() -> None:
    op.create_table(
        "announcements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("title_en", sa.String(length=200), nullable=True),
        sa.Column("title_ar", sa.String(length=200), nullable=True),
        sa.Column("body_en", sa.Text(), nullable=True),
        sa.Column("body_ar", sa.Text(), nullable=True),
        sa.Column("department_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_by_id", sa.Uuid(), nullable=True),
        sa.Column("expires_on", sa.Date(), nullable=True),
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
            "(status = 'draft') = (published_at IS NULL)",
            name=op.f("ck_announcements_published_at_matches"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'withdrawn')", name=op.f("ck_announcements_status")
        ),
        sa.CheckConstraint(
            "(title_ar IS NULL) = (body_ar IS NULL)", name=op.f("ck_announcements_arabic_complete")
        ),
        sa.CheckConstraint(
            "(title_en IS NULL) = (body_en IS NULL)", name=op.f("ck_announcements_english_complete")
        ),
        sa.CheckConstraint(
            "char_length(body_en) <= 10000 AND char_length(body_ar) <= 10000",
            name=op.f("ck_announcements_body_length"),
        ),
        sa.CheckConstraint(
            "title_en IS NOT NULL OR title_ar IS NOT NULL", name=op.f("ck_announcements_written")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_announcements_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            name=op.f("fk_announcements_organization_id_department_id_departments"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_announcements_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["published_by_id"], ["users.id"], name=op.f("fk_announcements_published_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_announcements_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_announcements")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_announcements_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_announcements_organization_id_department_id"),
        "announcements",
        ["organization_id", "department_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_announcements_organization_id_status_published_at"),
        "announcements",
        ["organization_id", "status", "published_at"],
        unique=False,
    )
    op.create_table(
        "employee_services",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("request_type_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=False),
        sa.Column("target_days", sa.SmallInteger(), nullable=True),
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
            "category IN ('documents', 'equipment', 'it_support', 'other')",
            name=op.f("ck_employee_services_category"),
        ),
        sa.CheckConstraint(
            "target_days BETWEEN 0 AND 365", name=op.f("ck_employee_services_target_days_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_employee_services_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            name=op.f("fk_employee_services_organization_id_department_id_departments"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "request_type_id"],
            ["request_types.organization_id", "request_types.id"],
            name=op.f("fk_employee_services_organization_id_request_type_id_request_types"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employee_services_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_employee_services_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employee_services")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_employee_services_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "request_type_id",
            name=op.f("uq_employee_services_organization_id_request_type_id"),
        ),
    )
    op.create_index(
        op.f("ix_employee_services_organization_id_department_id"),
        "employee_services",
        ["organization_id", "department_id"],
        unique=False,
    )
    op.create_table(
        "service_orders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_service_id", sa.Uuid(), nullable=False),
        sa.Column("generic_request_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("requester_user_id", sa.Uuid(), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="open", nullable=False),
        sa.Column("assignee_user_id", sa.Uuid(), nullable=True),
        sa.Column("due_on", sa.Date(), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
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
            "(status = 'open') = (assignee_user_id IS NULL)",
            name=op.f("ck_service_orders_assignee_matches"),
        ),
        sa.CheckConstraint(
            "(status IN ('open', 'in_progress')) = (closed_at IS NULL)",
            name=op.f("ck_service_orders_closed_at_matches"),
        ),
        sa.CheckConstraint(
            "status <> 'declined' OR note IS NOT NULL",
            name=op.f("ck_service_orders_declined_says_why"),
        ),
        sa.CheckConstraint(
            "status IN ('open', 'in_progress', 'done', 'declined')",
            name=op.f("ck_service_orders_status"),
        ),
        sa.CheckConstraint("char_length(note) <= 2000", name=op.f("ck_service_orders_note_length")),
        sa.ForeignKeyConstraint(
            ["assignee_user_id"],
            ["users.id"],
            name=op.f("fk_service_orders_assignee_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_service_orders_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            name=op.f("fk_service_orders_organization_id_department_id_departments"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_service_id"],
            ["employee_services.organization_id", "employee_services.id"],
            name=op.f("fk_service_orders_organization_id_employee_service_id_employee_services"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "generic_request_id"],
            ["generic_requests.organization_id", "generic_requests.id"],
            name=op.f("fk_service_orders_organization_id_generic_request_id_generic_requests"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_service_orders_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["requester_user_id"],
            ["users.id"],
            name=op.f("fk_service_orders_requester_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_service_orders_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_service_orders")),
        sa.UniqueConstraint(
            "organization_id",
            "generic_request_id",
            name=op.f("uq_service_orders_organization_id_generic_request_id"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_service_orders_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_service_orders_organization_id_department_id_status"),
        "service_orders",
        ["organization_id", "department_id", "status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_service_orders_organization_id_employee_service_id"),
        "service_orders",
        ["organization_id", "employee_service_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_service_orders_organization_id_requester_user_id"),
        "service_orders",
        ["organization_id", "requester_user_id"],
        unique=False,
    )
    op.add_column("request_types", sa.Column("department_id", sa.Uuid(), nullable=True))
    op.create_index(
        op.f("ix_request_types_organization_id_department_id"),
        "request_types",
        ["organization_id", "department_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("fk_request_types_organization_id_department_id_departments"),
        "request_types",
        "departments",
        ["organization_id", "department_id"],
        ["organization_id", "id"],
    )
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_constraint(
        op.f("fk_request_types_organization_id_department_id_departments"),
        "request_types",
        type_="foreignkey",
    )
    op.drop_index(
        op.f("ix_request_types_organization_id_department_id"), table_name="request_types"
    )
    op.drop_column("request_types", "department_id")
    op.drop_index(
        op.f("ix_service_orders_organization_id_requester_user_id"), table_name="service_orders"
    )
    op.drop_index(
        op.f("ix_service_orders_organization_id_employee_service_id"), table_name="service_orders"
    )
    op.drop_index(
        op.f("ix_service_orders_organization_id_department_id_status"), table_name="service_orders"
    )
    op.drop_table("service_orders")
    op.drop_index(
        op.f("ix_employee_services_organization_id_department_id"), table_name="employee_services"
    )
    op.drop_table("employee_services")
    op.drop_index(
        op.f("ix_announcements_organization_id_status_published_at"), table_name="announcements"
    )
    op.drop_index(
        op.f("ix_announcements_organization_id_department_id"), table_name="announcements"
    )
    op.drop_table("announcements")
