"""Add business locations, shifts, work schedules, and who works them (P3-04, D-103).

Two schedules of one employee never share a day, and neither do two shifts given to them, whatever
writes them. Seeds the new permissions with their template grants (PERMISSIONS §5.1), and says what
`organizations.view` now shows; the data is a snapshot and never imports application code. No
working time is built in: each organization enters its own.

Revision ID: 042b1cae80a3
Revises: ef46dcef6d20
Create Date: 2026-12-16 18:57:06.073209+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "042b1cae80a3"
down_revision: str | Sequence[str] | None = "ef46dcef6d20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# code: (English, Arabic)
_PERMISSIONS = {
    "organizations.locations.manage": (
        "Create, update, deactivate, and delete business locations, with their coordinates",
        "إنشاء مواقع العمل بإحداثياتها وتعديلها وإلغاء تفعيلها وحذفها",
    ),
    "attendance.view": (
        "View attendance: shifts, work schedules, and who works when",
        "عرض الحضور: الورديات وجداول العمل ومن يعمل ومتى",
    ),
    "attendance.schedules.manage": (
        "Set up shifts and work schedules, and say who works them",
        "إعداد الورديات وجداول العمل وتحديد من يعمل بها",
    ),
}
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("ceo", "all", ("attendance.view",)),
    ("auditor", "all", ("attendance.view",)),
    ("general_manager", "organization", ("attendance.view",)),
    ("department_manager", "department", ("attendance.view",)),
    ("hr_officer", "organization", ("attendance.view",)),
    ("hr_manager", "organization", tuple(_PERMISSIONS)),
)
# `organizations.view` shows business locations too: the texts before, then the new ones.
_VIEW_DESCRIPTIONS = (
    (
        "View the organization structure: companies, branches, departments, teams, positions, cost centers",
        "عرض الهيكل التنظيمي: الشركات والفروع والإدارات والفرق والمسميات الوظيفية ومراكز التكلفة",
    ),
    (
        "View the organization structure: companies, branches, departments, teams, positions, cost centers, business locations",
        "عرض الهيكل التنظيمي: الشركات والفروع والإدارات والفرق والمسميات الوظيفية ومراكز التكلفة ومواقع العمل",
    ),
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


def _describe_view(texts: tuple[str, str]) -> None:
    op.execute(
        sa.update(_permissions)
        .where(_permissions.c.code == "organizations.view")
        .values(description_en=texts[0], description_ar=texts[1])
    )


def upgrade() -> None:
    op.create_table(
        "shifts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("break_minutes", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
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
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_shifts_status")),
        sa.CheckConstraint(
            "break_minutes BETWEEN 0 AND 720", name=op.f("ck_shifts_break_minutes_range")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_shifts_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_shifts_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_shifts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_shifts_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shifts")),
        sa.UniqueConstraint("organization_id", "code", name=op.f("uq_shifts_organization_id_code")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_shifts_organization_id_id")),
    )
    op.create_table(
        "work_schedules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("cycle_days", sa.SmallInteger(), server_default="7", nullable=False),
        sa.Column("cycle_starts_on", sa.Date(), nullable=True),
        sa.Column("timezone", sa.String(length=64), nullable=True),
        sa.Column("follows_holidays", sa.Boolean(), server_default=sa.text("true"), nullable=False),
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
            "status IN ('active', 'inactive')", name=op.f("ck_work_schedules_status")
        ),
        sa.CheckConstraint(
            "cycle_days BETWEEN 1 AND 112", name=op.f("ck_work_schedules_cycle_days_range")
        ),
        sa.CheckConstraint(
            "cycle_starts_on IS NOT NULL OR cycle_days = 7",
            name=op.f("ck_work_schedules_weekly_cycle"),
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_work_schedules_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_work_schedules_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_work_schedules_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_work_schedules_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_work_schedules")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_work_schedules_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_work_schedules_organization_id_id")
        ),
    )
    op.create_table(
        "business_locations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=True),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("address_line", sa.String(length=300), nullable=True),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("radius_meters", sa.Integer(), nullable=True),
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
            "status IN ('active', 'inactive')", name=op.f("ck_business_locations_status")
        ),
        sa.CheckConstraint(
            "latitude BETWEEN -90 AND 90", name=op.f("ck_business_locations_latitude_range")
        ),
        sa.CheckConstraint(
            "longitude BETWEEN -180 AND 180", name=op.f("ck_business_locations_longitude_range")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_business_locations_name_present"),
        ),
        sa.CheckConstraint(
            "num_nulls(latitude, longitude, radius_meters) IN (0, 3)",
            name=op.f("ck_business_locations_position_together"),
        ),
        sa.CheckConstraint(
            "radius_meters BETWEEN 20 AND 5000",
            name=op.f("ck_business_locations_radius_meters_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_business_locations_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name=op.f("fk_business_locations_organization_id_branch_id_branches"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_business_locations_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_business_locations_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_business_locations")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_business_locations_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_business_locations_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_business_locations_organization_id_branch_id"),
        "business_locations",
        ["organization_id", "branch_id"],
        unique=False,
    )
    op.create_table(
        "work_schedule_days",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("work_schedule_id", sa.Uuid(), nullable=False),
        sa.Column("day", sa.SmallInteger(), nullable=False),
        sa.Column("shift_id", sa.Uuid(), nullable=False),
        sa.Column("work_mode", sa.String(length=20), server_default="office", nullable=False),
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
            "work_mode IN ('office', 'remote', 'site')",
            name=op.f("ck_work_schedule_days_work_mode"),
        ),
        sa.CheckConstraint("day BETWEEN 1 AND 112", name=op.f("ck_work_schedule_days_day_range")),
        sa.ForeignKeyConstraint(
            ["organization_id", "shift_id"],
            ["shifts.organization_id", "shifts.id"],
            name=op.f("fk_work_schedule_days_organization_id_shift_id_shifts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "work_schedule_id"],
            ["work_schedules.organization_id", "work_schedules.id"],
            name=op.f("fk_work_schedule_days_organization_id_work_schedule_id_work_schedules"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_work_schedule_days_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("work_schedule_id", "day", name=op.f("pk_work_schedule_days")),
    )
    op.create_index(
        op.f("ix_work_schedule_days_organization_id_shift_id"),
        "work_schedule_days",
        ["organization_id", "shift_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_work_schedule_days_organization_id_work_schedule_id"),
        "work_schedule_days",
        ["organization_id", "work_schedule_id"],
        unique=False,
    )
    op.create_table(
        "schedule_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("work_schedule_id", sa.Uuid(), nullable=False),
        sa.Column("cycle_offset", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=True),
        sa.Column("business_location_id", sa.Uuid(), nullable=True),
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
        postgresql.ExcludeConstraint(
            (sa.literal_column("employee_id"), "="),
            (sa.text("daterange(starts_on, ends_on, '[]')"), "&&"),
            using="gist",
            name="ex_schedule_assignments_no_overlap",
        ),
        sa.CheckConstraint(
            "cycle_offset BETWEEN 0 AND 111",
            name=op.f("ck_schedule_assignments_cycle_offset_range"),
        ),
        sa.CheckConstraint(
            "ends_on >= starts_on", name=op.f("ck_schedule_assignments_days_in_order")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_schedule_assignments_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "business_location_id"],
            ["business_locations.organization_id", "business_locations.id"],
            name=op.f(
                "fk_schedule_assignments_organization_id_business_location_id_business_locations"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_schedule_assignments_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "work_schedule_id"],
            ["work_schedules.organization_id", "work_schedules.id"],
            name=op.f("fk_schedule_assignments_organization_id_work_schedule_id_work_schedules"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_schedule_assignments_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_schedule_assignments_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_schedule_assignments")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_schedule_assignments_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_schedule_assignments_organization_id_business_location_id"),
        "schedule_assignments",
        ["organization_id", "business_location_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_schedule_assignments_organization_id_employee_id"),
        "schedule_assignments",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_schedule_assignments_organization_id_work_schedule_id"),
        "schedule_assignments",
        ["organization_id", "work_schedule_id"],
        unique=False,
    )
    op.create_table(
        "shift_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("shift_id", sa.Uuid(), nullable=True),
        sa.Column("work_mode", sa.String(length=20), nullable=True),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=True),
        sa.Column("business_location_id", sa.Uuid(), nullable=True),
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
        postgresql.ExcludeConstraint(
            (sa.literal_column("employee_id"), "="),
            (sa.text("daterange(starts_on, ends_on, '[]')"), "&&"),
            using="gist",
            name="ex_shift_assignments_no_overlap",
        ),
        sa.CheckConstraint(
            "business_location_id IS NULL OR coalesce(work_mode, 'remote') <> 'remote'",
            name=op.f("ck_shift_assignments_location_where_worked"),
        ),
        sa.CheckConstraint(
            "work_mode IN ('office', 'remote', 'site')", name=op.f("ck_shift_assignments_work_mode")
        ),
        sa.CheckConstraint(
            "(shift_id IS NULL) = (work_mode IS NULL)",
            name=op.f("ck_shift_assignments_work_mode_with_shift"),
        ),
        sa.CheckConstraint(
            "ends_on IS NOT NULL AND ends_on >= starts_on AND ends_on - starts_on < 31",
            name=op.f("ck_shift_assignments_days_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_shift_assignments_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "business_location_id"],
            ["business_locations.organization_id", "business_locations.id"],
            name=op.f(
                "fk_shift_assignments_organization_id_business_location_id_business_locations"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_shift_assignments_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "shift_id"],
            ["shifts.organization_id", "shifts.id"],
            name=op.f("fk_shift_assignments_organization_id_shift_id_shifts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_shift_assignments_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_shift_assignments_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_shift_assignments")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_shift_assignments_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_shift_assignments_organization_id_business_location_id"),
        "shift_assignments",
        ["organization_id", "business_location_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_shift_assignments_organization_id_employee_id"),
        "shift_assignments",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_shift_assignments_organization_id_shift_id"),
        "shift_assignments",
        ["organization_id", "shift_id"],
        unique=False,
    )
    _seed()
    _describe_view(_VIEW_DESCRIPTIONS[1])


def downgrade() -> None:
    _describe_view(_VIEW_DESCRIPTIONS[0])
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_index(
        op.f("ix_shift_assignments_organization_id_shift_id"), table_name="shift_assignments"
    )
    op.drop_index(
        op.f("ix_shift_assignments_organization_id_employee_id"), table_name="shift_assignments"
    )
    op.drop_index(
        op.f("ix_shift_assignments_organization_id_business_location_id"),
        table_name="shift_assignments",
    )
    op.drop_table("shift_assignments")
    op.drop_index(
        op.f("ix_schedule_assignments_organization_id_work_schedule_id"),
        table_name="schedule_assignments",
    )
    op.drop_index(
        op.f("ix_schedule_assignments_organization_id_employee_id"),
        table_name="schedule_assignments",
    )
    op.drop_index(
        op.f("ix_schedule_assignments_organization_id_business_location_id"),
        table_name="schedule_assignments",
    )
    op.drop_table("schedule_assignments")
    op.drop_index(
        op.f("ix_work_schedule_days_organization_id_work_schedule_id"),
        table_name="work_schedule_days",
    )
    op.drop_index(
        op.f("ix_work_schedule_days_organization_id_shift_id"), table_name="work_schedule_days"
    )
    op.drop_table("work_schedule_days")
    op.drop_index(
        op.f("ix_business_locations_organization_id_branch_id"), table_name="business_locations"
    )
    op.drop_table("business_locations")
    op.drop_table("work_schedules")
    op.drop_table("shifts")
