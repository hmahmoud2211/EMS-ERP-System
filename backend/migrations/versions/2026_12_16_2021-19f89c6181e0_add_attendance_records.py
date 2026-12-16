"""Add attendance records, their stays, corrections, overtime requests, and settings (P3-05, D-104).

Nobody is in two places at once, whatever writes the stays: an exclusion constraint over those that
count. Seeds the new permissions with their template grants (PERMISSIONS §5.1), and says what
`attendance.view` now shows; the data is a snapshot and never imports application code. No grace,
limit, or rate is built in: each organization enters its own.

Revision ID: 19f89c6181e0
Revises: 042b1cae80a3
Create Date: 2026-12-16 20:21:13.872855+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "19f89c6181e0"
down_revision: str | Sequence[str] | None = "042b1cae80a3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# code: (English, Arabic)
_PERMISSIONS = {
    "attendance.records.manage": (
        "Enter other people's attendance, and count their days again after a change of plan",
        "إدخال حضور الآخرين وإعادة احتساب أيامهم بعد تغيير الخطة",
    ),
    "attendance.policies.manage": (
        "Set how attendance is counted: grace periods, absences, time limits, and the location rule",
        "تحديد طريقة احتساب الحضور: فترات السماح والغياب والمهل وقاعدة الموقع",
    ),
}
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("hr_manager", "organization", tuple(_PERMISSIONS)),
    ("hr_officer", "organization", ("attendance.records.manage",)),
)
# `attendance.view` shows what was worked too: the texts before, then the new ones.
_VIEW_DESCRIPTIONS = (
    (
        "View attendance: shifts, work schedules, and who works when",
        "عرض الحضور: الورديات وجداول العمل ومن يعمل ومتى",
    ),
    (
        "View attendance: shifts, work schedules, who works when, and what was worked",
        "عرض الحضور: الورديات وجداول العمل ومن يعمل ومتى وما تم العمل به",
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
        .where(_permissions.c.code == "attendance.view")
        .values(description_en=texts[0], description_ar=texts[1])
    )


def upgrade() -> None:
    op.create_table(
        "attendance_settings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column(
            "late_grace_minutes", sa.SmallInteger(), server_default=sa.text("0"), nullable=False
        ),
        sa.Column(
            "early_leave_grace_minutes",
            sa.SmallInteger(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("absences_from", sa.Date(), nullable=True),
        sa.Column(
            "correction_days", sa.SmallInteger(), server_default=sa.text("31"), nullable=False
        ),
        sa.Column("offline_hours", sa.SmallInteger(), server_default=sa.text("72"), nullable=False),
        sa.Column(
            "location_required", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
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
            "correction_days BETWEEN 1 AND 366",
            name=op.f("ck_attendance_settings_correction_days_range"),
        ),
        sa.CheckConstraint(
            "early_leave_grace_minutes BETWEEN 0 AND 240",
            name=op.f("ck_attendance_settings_early_leave_grace_minutes_range"),
        ),
        sa.CheckConstraint(
            "late_grace_minutes BETWEEN 0 AND 240",
            name=op.f("ck_attendance_settings_late_grace_minutes_range"),
        ),
        sa.CheckConstraint(
            "offline_hours BETWEEN 1 AND 336",
            name=op.f("ck_attendance_settings_offline_hours_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_attendance_settings_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_attendance_settings_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_attendance_settings_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attendance_settings")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_attendance_settings_organization_id_id")
        ),
        sa.UniqueConstraint("organization_id", name=op.f("uq_attendance_settings_organization_id")),
    )
    op.create_table(
        "attendance_corrections",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("origin", sa.String(length=20), nullable=False),
        sa.Column("number", sa.String(length=60), nullable=True),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("reason", sa.String(length=1000), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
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
            "(number IS NULL) = (origin = 'entry')",
            name=op.f("ck_attendance_corrections_number_of_a_request"),
        ),
        sa.CheckConstraint(
            "origin IN ('request', 'entry')", name=op.f("ck_attendance_corrections_origin")
        ),
        sa.CheckConstraint(
            "status IN ('in_review', 'approved', 'rejected', 'returned', 'cancelled')",
            name=op.f("ck_attendance_corrections_status"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_attendance_corrections_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_attendance_corrections_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_attendance_corrections_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_attendance_corrections_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attendance_corrections")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_attendance_corrections_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "number",
            name=op.f("uq_attendance_corrections_organization_id_number"),
        ),
    )
    op.create_index(
        op.f("ix_attendance_corrections_organization_id_employee_id_work_date"),
        "attendance_corrections",
        ["organization_id", "employee_id", "work_date"],
        unique=False,
    )
    op.create_index(
        "uq_attendance_corrections_open",
        "attendance_corrections",
        ["employee_id", "work_date"],
        unique=True,
        postgresql_where=sa.text("status IN ('in_review', 'returned')"),
    )
    op.create_table(
        "attendance_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("day_kind", sa.String(length=20), nullable=True),
        sa.Column("plan_source", sa.String(length=20), nullable=True),
        sa.Column("shift_id", sa.Uuid(), nullable=True),
        sa.Column("planned_starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("planned_ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "planned_break_minutes", sa.SmallInteger(), server_default=sa.text("0"), nullable=False
        ),
        sa.Column("planned_minutes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("planned_work_mode", sa.String(length=20), nullable=True),
        sa.Column("planned_location_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("worked_minutes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("late_minutes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("early_leave_minutes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("extra_minutes", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("closes_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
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
            "day_kind IN ('working', 'half_holiday', 'holiday', 'day_off')",
            name=op.f("ck_attendance_records_day_kind"),
        ),
        sa.CheckConstraint(
            "plan_source IN ('calendar', 'schedule', 'shift')",
            name=op.f("ck_attendance_records_plan_source"),
        ),
        sa.CheckConstraint(
            "planned_work_mode IN ('office', 'remote', 'site')",
            name=op.f("ck_attendance_records_planned_work_mode"),
        ),
        sa.CheckConstraint(
            "status IN ('open', 'present', 'incomplete', 'absent', 'off')",
            name=op.f("ck_attendance_records_status"),
        ),
        sa.CheckConstraint(
            "(planned_starts_at IS NULL) = (planned_ends_at IS NULL) AND planned_ends_at > planned_starts_at",
            name=op.f("ck_attendance_records_planned_hours"),
        ),
        sa.CheckConstraint(
            "least(planned_minutes, planned_break_minutes, worked_minutes, late_minutes, early_leave_minutes, extra_minutes) >= 0",
            name=op.f("ck_attendance_records_counts_not_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_attendance_records_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "planned_location_id"],
            ["business_locations.organization_id", "business_locations.id"],
            name=op.f(
                "fk_attendance_records_organization_id_planned_location_id_business_locations"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "shift_id"],
            ["shifts.organization_id", "shifts.id"],
            name=op.f("fk_attendance_records_organization_id_shift_id_shifts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_attendance_records_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attendance_records")),
        sa.UniqueConstraint(
            "organization_id",
            "employee_id",
            "work_date",
            name=op.f("uq_attendance_records_organization_id_employee_id_work_date"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_attendance_records_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_attendance_records_organization_id_shift_id"),
        "attendance_records",
        ["organization_id", "shift_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_attendance_records_organization_id_work_date"),
        "attendance_records",
        ["organization_id", "work_date"],
        unique=False,
    )
    op.create_index(
        "ix_attendance_records_to_close",
        "attendance_records",
        ["closes_at"],
        unique=False,
        postgresql_where=sa.text("closed_at IS NULL"),
    )
    op.create_table(
        "overtime_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=60), nullable=False),
        sa.Column("minutes", sa.SmallInteger(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("work_date", sa.Date(), nullable=False),
        sa.Column("reason", sa.String(length=1000), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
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
            "status IN ('in_review', 'approved', 'rejected', 'returned', 'cancelled')",
            name=op.f("ck_overtime_requests_status"),
        ),
        sa.CheckConstraint(
            "minutes BETWEEN 1 AND 1440", name=op.f("ck_overtime_requests_minutes_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_overtime_requests_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_overtime_requests_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_overtime_requests_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_overtime_requests_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_overtime_requests")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_overtime_requests_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_overtime_requests_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_overtime_requests_organization_id_employee_id_work_date"),
        "overtime_requests",
        ["organization_id", "employee_id", "work_date"],
        unique=False,
    )
    op.create_index(
        "uq_overtime_requests_open",
        "overtime_requests",
        ["employee_id", "work_date"],
        unique=True,
        postgresql_where=sa.text("status IN ('in_review', 'returned')"),
    )
    op.create_table(
        "attendance_correction_stays",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("correction_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("check_in_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("check_out_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("work_mode", sa.String(length=20), nullable=False),
        sa.Column("business_location_id", sa.Uuid(), nullable=True),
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
            name=op.f("ck_attendance_correction_stays_work_mode"),
        ),
        sa.CheckConstraint(
            "check_out_at > check_in_at", name=op.f("ck_attendance_correction_stays_in_order")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "business_location_id"],
            ["business_locations.organization_id", "business_locations.id"],
            name=op.f(
                "fk_attendance_correction_stays_organization_id_business_location_id_business_locations"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "correction_id"],
            ["attendance_corrections.organization_id", "attendance_corrections.id"],
            name=op.f(
                "fk_attendance_correction_stays_organization_id_correction_id_attendance_corrections"
            ),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_attendance_correction_stays_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint(
            "correction_id", "position", name=op.f("pk_attendance_correction_stays")
        ),
    )
    op.create_index(
        op.f("ix_attendance_correction_stays_organization_id_correction_id"),
        "attendance_correction_stays",
        ["organization_id", "correction_id"],
        unique=False,
    )
    op.create_table(
        "attendance_stays",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("attendance_record_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("check_in_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("check_out_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("check_in_received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("check_out_received_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("check_in_method", sa.String(length=20), nullable=False),
        sa.Column("check_out_method", sa.String(length=20), nullable=True),
        sa.Column("work_mode", sa.String(length=20), nullable=False),
        sa.Column("business_location_id", sa.Uuid(), nullable=True),
        sa.Column("check_in_place", sa.String(length=20), nullable=True),
        sa.Column("check_out_place", sa.String(length=20), nullable=True),
        sa.Column("check_in_distance_meters", sa.Integer(), nullable=True),
        sa.Column("check_out_distance_meters", sa.Integer(), nullable=True),
        sa.Column("correction_id", sa.Uuid(), nullable=True),
        sa.Column("replaced_by_id", sa.Uuid(), nullable=True),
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
        postgresql.ExcludeConstraint(
            (sa.literal_column("employee_id"), "="),
            (sa.text("tstzrange(check_in_at, check_out_at)"), "&&"),
            where=sa.text("replaced_by_id IS NULL AND check_out_at IS NOT NULL"),
            using="gist",
            name="ex_attendance_stays_no_overlap",
        ),
        sa.CheckConstraint(
            "check_in_method IN ('mobile', 'manual')",
            name=op.f("ck_attendance_stays_check_in_method"),
        ),
        sa.CheckConstraint(
            "check_in_place IN ('inside', 'outside', 'unknown')",
            name=op.f("ck_attendance_stays_check_in_place"),
        ),
        sa.CheckConstraint(
            "check_out_method IN ('mobile', 'manual')",
            name=op.f("ck_attendance_stays_check_out_method"),
        ),
        sa.CheckConstraint(
            "check_out_place IN ('inside', 'outside', 'unknown')",
            name=op.f("ck_attendance_stays_check_out_place"),
        ),
        sa.CheckConstraint(
            "work_mode IN ('office', 'remote', 'site')", name=op.f("ck_attendance_stays_work_mode")
        ),
        sa.CheckConstraint(
            "(check_out_at IS NULL) = (check_out_method IS NULL) AND (check_out_at IS NULL) = (check_out_received_at IS NULL)",
            name=op.f("ck_attendance_stays_check_out_whole"),
        ),
        sa.CheckConstraint("check_out_at > check_in_at", name=op.f("ck_attendance_stays_in_order")),
        sa.CheckConstraint(
            "least(check_in_distance_meters, check_out_distance_meters) >= 0",
            name=op.f("ck_attendance_stays_distances"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "attendance_record_id"],
            ["attendance_records.organization_id", "attendance_records.id"],
            name=op.f(
                "fk_attendance_stays_organization_id_attendance_record_id_attendance_records"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "business_location_id"],
            ["business_locations.organization_id", "business_locations.id"],
            name=op.f(
                "fk_attendance_stays_organization_id_business_location_id_business_locations"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "correction_id"],
            ["attendance_corrections.organization_id", "attendance_corrections.id"],
            name=op.f("fk_attendance_stays_organization_id_correction_id_attendance_corrections"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_attendance_stays_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "replaced_by_id"],
            ["attendance_corrections.organization_id", "attendance_corrections.id"],
            name=op.f("fk_attendance_stays_organization_id_replaced_by_id_attendance_corrections"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_attendance_stays_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_attendance_stays")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_attendance_stays_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_attendance_stays_organization_id_attendance_record_id"),
        "attendance_stays",
        ["organization_id", "attendance_record_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_attendance_stays_organization_id_employee_id_check_in_at"),
        "attendance_stays",
        ["organization_id", "employee_id", "check_in_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_attendance_stays_organization_id_replaced_by_id"),
        "attendance_stays",
        ["organization_id", "replaced_by_id"],
        unique=False,
    )
    op.create_index(
        "uq_attendance_stays_open",
        "attendance_stays",
        ["attendance_record_id"],
        unique=True,
        postgresql_where=sa.text("replaced_by_id IS NULL AND check_out_at IS NULL"),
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
        "uq_attendance_stays_open",
        table_name="attendance_stays",
        postgresql_where=sa.text("replaced_by_id IS NULL AND check_out_at IS NULL"),
    )
    op.drop_index(
        op.f("ix_attendance_stays_organization_id_replaced_by_id"), table_name="attendance_stays"
    )
    op.drop_index(
        op.f("ix_attendance_stays_organization_id_employee_id_check_in_at"),
        table_name="attendance_stays",
    )
    op.drop_index(
        op.f("ix_attendance_stays_organization_id_attendance_record_id"),
        table_name="attendance_stays",
    )
    op.drop_table("attendance_stays")
    op.drop_index(
        op.f("ix_attendance_correction_stays_organization_id_correction_id"),
        table_name="attendance_correction_stays",
    )
    op.drop_table("attendance_correction_stays")
    op.drop_index(
        "uq_overtime_requests_open",
        table_name="overtime_requests",
        postgresql_where=sa.text("status IN ('in_review', 'returned')"),
    )
    op.drop_index(
        op.f("ix_overtime_requests_organization_id_employee_id_work_date"),
        table_name="overtime_requests",
    )
    op.drop_table("overtime_requests")
    op.drop_index(
        "ix_attendance_records_to_close",
        table_name="attendance_records",
        postgresql_where=sa.text("closed_at IS NULL"),
    )
    op.drop_index(
        op.f("ix_attendance_records_organization_id_work_date"), table_name="attendance_records"
    )
    op.drop_index(
        op.f("ix_attendance_records_organization_id_shift_id"), table_name="attendance_records"
    )
    op.drop_table("attendance_records")
    op.drop_index(
        "uq_attendance_corrections_open",
        table_name="attendance_corrections",
        postgresql_where=sa.text("status IN ('in_review', 'returned')"),
    )
    op.drop_index(
        op.f("ix_attendance_corrections_organization_id_employee_id_work_date"),
        table_name="attendance_corrections",
    )
    op.drop_table("attendance_corrections")
    op.drop_table("attendance_settings")
