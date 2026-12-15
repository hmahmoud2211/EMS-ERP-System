"""Add work calendars with their holidays, and calendar events with their attendees (P2-07, D-093).

Seeds the module's permissions with their template grants (PERMISSIONS §6.5). The data is a
snapshot: it never imports application code. No working week and no holiday is built in.

Revision ID: 21ca0019b658
Revises: 38991f04d1f6
Create Date: 2026-12-15 14:09:08.815550+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "21ca0019b658"
down_revision: str | Sequence[str] | None = "38991f04d1f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# code: (English, Arabic, sensitive, whether a data scope means something).
_PERMISSIONS = {
    "calendar.view": (
        "View the calendar: events, working days, and holidays",
        "عرض التقويم: الأحداث وأيام العمل والعطلات",
        False,
        False,
    ),
    "calendar.events.create": (
        "Plan events, for the people the scope reaches",
        "تنظيم أحداث للأشخاص الذين يشملهم النطاق",
        False,
        True,
    ),
    "calendar.events.manage": (
        "Change and cancel other people's events, except private meetings",
        "تعديل أحداث الآخرين وإلغاؤها، عدا الاجتماعات الخاصة",
        False,
        True,
    ),
    "calendar.work_calendars.manage": (
        "Set the working week, its hours, and which branches use it",
        "تحديد أسبوع العمل وساعاته والفروع التي تتبعه",
        False,
        False,
    ),
    "calendar.holidays.manage": (
        "Enter and change public holidays",
        "إدخال العطلات الرسمية وتعديلها",
        False,
        False,
    ),
}
# Every internal template reads the calendar. `calendar.view` has no data scope of its own.
_READERS = {
    **dict.fromkeys(("super_admin", "ceo", "auditor"), "all"),
    **dict.fromkeys(
        (
            *("general_manager", "department_manager", "hr_manager", "hr_officer"),
            *("finance_manager", "accountant", "sales_manager", "sales_engineer"),
            *("project_manager", "project_engineer", "site_engineer", "procurement_manager"),
            *("purchasing_officer", "warehouse_manager", "warehouse_keeper"),
            *("maintenance_engineer", "it_admin", "employee"),
        ),
        "organization",
    ),
}
# (template, data scope, codes) besides `calendar.view`. A project manager plans the meetings of
# the people they invite, until projects exist (Phase 5).
_WRITERS = (
    ("super_admin", "all", tuple(code for code in _PERMISSIONS if code != "calendar.view")),
    (
        "hr_manager",
        "organization",
        ("calendar.events.create", "calendar.events.manage", "calendar.holidays.manage"),
    ),
    ("department_manager", "department", ("calendar.events.create",)),
    ("project_manager", "own", ("calendar.events.create",)),
)
_GRANTS = (
    *((template, scope, ("calendar.view",)) for template, scope in _READERS.items()),
    *_WRITERS,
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


def _seed() -> None:
    templates = sa.text("SELECT code, id FROM roles WHERE organization_id IS NULL")
    roles: dict[str, uuid.UUID] = {row.code: row.id for row in op.get_bind().execute(templates)}
    ids = {code: uuid.uuid7() for code in _PERMISSIONS}
    permissions = []
    for code, (english, arabic, sensitive, scoped) in _PERMISSIONS.items():
        _, *middle, action = code.split(".")
        permissions.append(
            {
                "id": ids[code],
                "code": code,
                "module_id": "calendar",
                "resource": middle[0] if middle else None,
                "action": action,
                "description_en": english,
                "description_ar": arabic,
                "is_sensitive": sensitive,
                "scope_applicable": scoped,
            }
        )
    op.bulk_insert(_permissions, permissions)
    op.bulk_insert(
        _role_permissions,
        [
            {"role_id": roles[role], "permission_id": ids[code], "data_scope": scope}
            for role, scope, codes in _GRANTS
            for code in codes
        ],
    )



def upgrade() -> None:
    op.create_table(
        "work_calendars",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("timezone", sa.String(length=64), nullable=True),
        sa.Column("is_default", sa.Boolean(), server_default=sa.text("false"), nullable=False),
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
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_work_calendars_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_work_calendars_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_work_calendars_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_work_calendars_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_work_calendars")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_work_calendars_organization_id_id")
        ),
    )
    op.create_index(
        "uq_work_calendars_default",
        "work_calendars",
        ["organization_id"],
        unique=True,
        postgresql_where=sa.text("is_default"),
    )
    op.create_table(
        "public_holidays",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("work_calendar_id", sa.Uuid(), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("is_half_day", sa.Boolean(), server_default=sa.text("false"), nullable=False),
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
            "NOT is_half_day OR ends_on = starts_on",
            name=op.f("ck_public_holidays_half_day_single"),
        ),
        sa.CheckConstraint(
            "ends_on >= starts_on AND ends_on - starts_on < 31",
            name=op.f("ck_public_holidays_days_range"),
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_public_holidays_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_public_holidays_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "work_calendar_id"],
            ["work_calendars.organization_id", "work_calendars.id"],
            name=op.f("fk_public_holidays_organization_id_work_calendar_id_work_calendars"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_public_holidays_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_public_holidays_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_public_holidays")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_public_holidays_organization_id_id")
        ),
        sa.UniqueConstraint(
            "work_calendar_id",
            "starts_on",
            name=op.f("uq_public_holidays_work_calendar_id_starts_on"),
        ),
    )
    op.create_index(
        op.f("ix_public_holidays_organization_id_work_calendar_id"),
        "public_holidays",
        ["organization_id", "work_calendar_id"],
        unique=False,
    )
    op.create_table(
        "work_calendar_branches",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=False),
        sa.Column("work_calendar_id", sa.Uuid(), nullable=False),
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
        sa.ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name=op.f("fk_work_calendar_branches_organization_id_branch_id_branches"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "work_calendar_id"],
            ["work_calendars.organization_id", "work_calendars.id"],
            name=op.f("fk_work_calendar_branches_organization_id_work_calendar_id_work_calendars"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_work_calendar_branches_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("branch_id", name=op.f("pk_work_calendar_branches")),
    )
    op.create_index(
        op.f("ix_work_calendar_branches_organization_id_work_calendar_id"),
        "work_calendar_branches",
        ["organization_id", "work_calendar_id"],
        unique=False,
    )
    op.create_table(
        "work_calendar_days",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("work_calendar_id", sa.Uuid(), nullable=False),
        sa.Column("weekday", sa.SmallInteger(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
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
            "end_time > start_time", name=op.f("ck_work_calendar_days_hours_in_order")
        ),
        sa.CheckConstraint(
            "weekday BETWEEN 1 AND 7", name=op.f("ck_work_calendar_days_weekday_range")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "work_calendar_id"],
            ["work_calendars.organization_id", "work_calendars.id"],
            name=op.f("fk_work_calendar_days_organization_id_work_calendar_id_work_calendars"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_work_calendar_days_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("work_calendar_id", "weekday", name=op.f("pk_work_calendar_days")),
    )
    op.create_index(
        op.f("ix_work_calendar_days_organization_id_work_calendar_id"),
        "work_calendar_days",
        ["organization_id", "work_calendar_id"],
        unique=False,
    )
    op.create_table(
        "calendar_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("location", sa.String(length=200), nullable=True),
        sa.Column("event_type", sa.String(length=12), nullable=False),
        sa.Column("visibility", sa.String(length=12), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=True),
        sa.Column("organizer_user_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=12), server_default="scheduled", nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=True),
        sa.Column("ends_on", sa.Date(), nullable=True),
        sa.Column("remind_minutes_before", sa.Integer(), nullable=True),
        sa.Column("reminded_for", sa.DateTime(timezone=True), nullable=True),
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
            "(visibility = 'department') = (department_id IS NOT NULL)",
            name=op.f("ck_calendar_events_department_audience"),
        ),
        sa.CheckConstraint(
            "event_type IN ('company', 'department', 'meeting', 'deadline')",
            name=op.f("ck_calendar_events_event_type"),
        ),
        sa.CheckConstraint(
            "status IN ('scheduled', 'cancelled')", name=op.f("ck_calendar_events_status")
        ),
        sa.CheckConstraint(
            "visibility IN ('organization', 'department', 'invitees')",
            name=op.f("ck_calendar_events_visibility"),
        ),
        sa.CheckConstraint(
            "(starts_on IS NULL) = (ends_on IS NULL)",
            name=op.f("ck_calendar_events_dates_together"),
        ),
        sa.CheckConstraint(
            "char_length(description) <= 2000", name=op.f("ck_calendar_events_description_length")
        ),
        sa.CheckConstraint("ends_at >= starts_at", name=op.f("ck_calendar_events_times_in_order")),
        sa.CheckConstraint("ends_on >= starts_on", name=op.f("ck_calendar_events_dates_in_order")),
        sa.CheckConstraint(
            "remind_minutes_before BETWEEN 0 AND 20160",
            name=op.f("ck_calendar_events_remind_minutes_before_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_calendar_events_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            name=op.f("fk_calendar_events_organization_id_department_id_departments"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_calendar_events_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["organizer_user_id"],
            ["users.id"],
            name=op.f("fk_calendar_events_organizer_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_calendar_events_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calendar_events")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_calendar_events_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_calendar_events_organization_id_department_id"),
        "calendar_events",
        ["organization_id", "department_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_calendar_events_organization_id_starts_at"),
        "calendar_events",
        ["organization_id", "starts_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_calendar_events_organizer_user_id"),
        "calendar_events",
        ["organizer_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_calendar_events_reminders",
        "calendar_events",
        ["starts_at"],
        unique=False,
        postgresql_where=sa.text("remind_minutes_before IS NOT NULL AND status = 'scheduled'"),
    )
    op.create_table(
        "event_attendees",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("calendar_event_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("response", sa.String(length=12), server_default="pending", nullable=False),
        sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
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
            "response IN ('pending', 'accepted', 'declined')",
            name=op.f("ck_event_attendees_response"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "calendar_event_id"],
            ["calendar_events.organization_id", "calendar_events.id"],
            name=op.f("fk_event_attendees_organization_id_calendar_event_id_calendar_events"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_event_attendees_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_event_attendees_user_id_users")
        ),
        sa.PrimaryKeyConstraint("calendar_event_id", "user_id", name=op.f("pk_event_attendees")),
    )
    op.create_index(
        op.f("ix_event_attendees_organization_id_user_id"),
        "event_attendees",
        ["organization_id", "user_id"],
        unique=False,
    )
    _seed()


def downgrade() -> None:
    for statement in (
        "DELETE FROM role_permissions WHERE permission_id IN"
        " (SELECT id FROM permissions WHERE module_id = 'calendar')",
        "DELETE FROM permissions WHERE module_id = 'calendar'",
    ):
        op.execute(statement)
    op.drop_index(op.f("ix_event_attendees_organization_id_user_id"), table_name="event_attendees")
    op.drop_table("event_attendees")
    op.drop_index(
        "ix_calendar_events_reminders",
        table_name="calendar_events",
        postgresql_where=sa.text("remind_minutes_before IS NOT NULL AND status = 'scheduled'"),
    )
    op.drop_index(op.f("ix_calendar_events_organizer_user_id"), table_name="calendar_events")
    op.drop_index(
        op.f("ix_calendar_events_organization_id_starts_at"), table_name="calendar_events"
    )
    op.drop_index(
        op.f("ix_calendar_events_organization_id_department_id"), table_name="calendar_events"
    )
    op.drop_table("calendar_events")
    op.drop_index(
        op.f("ix_work_calendar_days_organization_id_work_calendar_id"),
        table_name="work_calendar_days",
    )
    op.drop_table("work_calendar_days")
    op.drop_index(
        op.f("ix_work_calendar_branches_organization_id_work_calendar_id"),
        table_name="work_calendar_branches",
    )
    op.drop_table("work_calendar_branches")
    op.drop_index(
        op.f("ix_public_holidays_organization_id_work_calendar_id"), table_name="public_holidays"
    )
    op.drop_table("public_holidays")
    op.drop_index(
        "uq_work_calendars_default",
        table_name="work_calendars",
        postgresql_where=sa.text("is_default"),
    )
    op.drop_table("work_calendars")
