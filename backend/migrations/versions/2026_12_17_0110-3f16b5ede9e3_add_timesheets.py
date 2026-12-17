"""add timesheets

Revision ID: 3f16b5ede9e3
Revises: 56e034c95c4c
Create Date: 2026-12-17 01:10:59.043482+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "3f16b5ede9e3"
down_revision: str | Sequence[str] | None = "56e034c95c4c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "timesheets.view": (
        "View the timesheets that others sent",
        "عرض كشوف ساعات العمل التي أرسلها الآخرون",
    ),
    "timesheets.activities.manage": (
        "Set up activity codes, and the day a timesheet week begins",
        "إعداد رموز الأنشطة واليوم الذي يبدأ به أسبوع كشف الساعات",
    ),
    "timesheets.reopen": (
        "Open other people's approved timesheets again",
        "إعادة فتح كشوف ساعات الآخرين بعد اعتمادها",
    ),
}
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("ceo", "all", ("timesheets.view",)),
    ("auditor", "all", ("timesheets.view",)),
    ("general_manager", "organization", ("timesheets.view",)),
    ("department_manager", "department", ("timesheets.view",)),
    ("hr_manager", "organization", tuple(_PERMISSIONS)),
    ("hr_officer", "organization", ("timesheets.view",)),
    ("finance_manager", "organization", ("timesheets.view",)),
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
                "scope_applicable": True,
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
        "activity_codes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("status", sa.String(length=20), server_default="active", nullable=False),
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
            "status IN ('active', 'inactive')", name=op.f("ck_activity_codes_status")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_activity_codes_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_activity_codes_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_activity_codes_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_activity_codes_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_activity_codes")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_activity_codes_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_activity_codes_organization_id_id")
        ),
    )
    op.create_table(
        "timesheet_settings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("week_start", sa.SmallInteger(), server_default=sa.text("7"), nullable=False),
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
            "week_start BETWEEN 1 AND 7", name=op.f("ck_timesheet_settings_week_start_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_timesheet_settings_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_timesheet_settings_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_timesheet_settings_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_timesheet_settings")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_timesheet_settings_organization_id_id")
        ),
        sa.UniqueConstraint("organization_id", name=op.f("uq_timesheet_settings_organization_id")),
    )
    op.create_table(
        "timesheets",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=60), nullable=True),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("week_starts_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reopen_reason", sa.String(length=1000), nullable=True),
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
            "number IS NOT NULL OR status = 'draft'", name=op.f("ck_timesheets_number_once_sent")
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'returned', 'rejected', 'approved')",
            name=op.f("ck_timesheets_status"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_timesheets_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_timesheets_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_timesheets_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_timesheets_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_timesheets")),
        sa.UniqueConstraint(
            "organization_id",
            "employee_id",
            "week_starts_on",
            name=op.f("uq_timesheets_organization_id_employee_id_week_starts_on"),
        ),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_timesheets_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_timesheets_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_timesheets_organization_id_week_starts_on"),
        "timesheets",
        ["organization_id", "week_starts_on"],
        unique=False,
    )
    op.create_table(
        "timesheet_entries",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("timesheet_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("activity_code_id", sa.Uuid(), nullable=False),
        sa.Column("cost_center_id", sa.Uuid(), nullable=True),
        sa.Column("minutes", sa.SmallInteger(), nullable=False),
        sa.Column("note", sa.String(length=500), nullable=True),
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
            "minutes BETWEEN 1 AND 1440", name=op.f("ck_timesheet_entries_minutes_range")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "activity_code_id"],
            ["activity_codes.organization_id", "activity_codes.id"],
            name=op.f("fk_timesheet_entries_organization_id_activity_code_id_activity_codes"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "cost_center_id"],
            ["cost_centers.organization_id", "cost_centers.id"],
            name=op.f("fk_timesheet_entries_organization_id_cost_center_id_cost_centers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "timesheet_id"],
            ["timesheets.organization_id", "timesheets.id"],
            name=op.f("fk_timesheet_entries_organization_id_timesheet_id_timesheets"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_timesheet_entries_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("timesheet_id", "position", name=op.f("pk_timesheet_entries")),
    )
    op.create_index(
        op.f("ix_timesheet_entries_organization_id_activity_code_id"),
        "timesheet_entries",
        ["organization_id", "activity_code_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_timesheet_entries_organization_id_cost_center_id"),
        "timesheet_entries",
        ["organization_id", "cost_center_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_timesheet_entries_organization_id_timesheet_id"),
        "timesheet_entries",
        ["organization_id", "timesheet_id"],
        unique=False,
    )
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_index(
        op.f("ix_timesheet_entries_organization_id_timesheet_id"), table_name="timesheet_entries"
    )
    op.drop_index(
        op.f("ix_timesheet_entries_organization_id_cost_center_id"), table_name="timesheet_entries"
    )
    op.drop_index(
        op.f("ix_timesheet_entries_organization_id_activity_code_id"),
        table_name="timesheet_entries",
    )
    op.drop_table("timesheet_entries")
    op.drop_index(op.f("ix_timesheets_organization_id_week_starts_on"), table_name="timesheets")
    op.drop_table("timesheets")
    op.drop_table("timesheet_settings")
    op.drop_table("activity_codes")
