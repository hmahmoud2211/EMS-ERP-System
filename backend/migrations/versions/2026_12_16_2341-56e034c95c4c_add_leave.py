"""add leave

Revision ID: 56e034c95c4c
Revises: 7a4a421ee2d2
Create Date: 2026-12-16 23:41:16.030040+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "56e034c95c4c"
down_revision: str | Sequence[str] | None = "7a4a421ee2d2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# The permissions and their default grants as they were when this migration was written: later changes
# to the catalogue come with migrations of their own.
_PERMISSIONS = {
    "leave.view": (
        "View leave: types, policies, balances, and requests, without what they are for",
        "عرض الإجازات: الأنواع والسياسات والأرصدة والطلبات، دون أسبابها",
    ),
    "leave.types.manage": (
        "Set up the types of leave",
        "إعداد أنواع الإجازات",
    ),
    "leave.policies.manage": (
        "Set the rules of leave: how many days, what carries over, notice, and the leave year",
        "تحديد قواعد الإجازات: عدد الأيام وما يُرحَّل منها ومهلة الطلب وسنة الإجازات",
    ),
    "leave.requests.manage": (
        "Enter other people's leave, and cancel it once it is approved",
        "إدخال إجازات الآخرين وإلغاؤها بعد اعتمادها",
    ),
    "leave.balances.adjust": (
        "Give or take days of other people's leave balances",
        "إضافة أيام إلى أرصدة إجازات الآخرين أو خصمها",
    ),
    "leave.calendar.view": (
        "See who is away, and when",
        "معرفة من في إجازة ومتى",
    ),
    "leave.documents.view": (
        "See what leave is for, and its documents, such as medical certificates",
        "عرض أسباب الإجازات ومستنداتها، مثل الشهادات الطبية",
    ),
}
_SENSITIVE = {"leave.balances.adjust", "leave.documents.view"}
_SEEN = ("leave.view", "leave.calendar.view")
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("ceo", "all", _SEEN),
    ("auditor", "all", _SEEN),
    ("general_manager", "organization", _SEEN),
    ("department_manager", "department", _SEEN),
    ("hr_manager", "organization", tuple(_PERMISSIONS)),
    ("hr_officer", "organization", (*_SEEN, "leave.requests.manage")),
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
                "is_sensitive": code in _SENSITIVE,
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


def _guard_ledger() -> None:
    """Entries are only ever added."""
    op.execute(
        "CREATE TRIGGER leave_ledger_entries_append_only"
        " BEFORE UPDATE OR DELETE ON leave_ledger_entries"
        " FOR EACH ROW EXECUTE FUNCTION refuse_change()"
    )
    op.execute(
        "CREATE TRIGGER leave_ledger_entries_no_truncate"
        " BEFORE TRUNCATE ON leave_ledger_entries"
        " FOR EACH STATEMENT EXECUTE FUNCTION refuse_change()"
    )


def upgrade() -> None:
    op.create_table(
        "leave_settings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column(
            "year_start_month", sa.SmallInteger(), server_default=sa.text("1"), nullable=False
        ),
        sa.Column("closed_through", sa.Date(), nullable=True),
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
            "year_start_month BETWEEN 1 AND 12",
            name=op.f("ck_leave_settings_year_start_month_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_leave_settings_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_leave_settings_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_leave_settings_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leave_settings")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_leave_settings_organization_id_id")
        ),
        sa.UniqueConstraint("organization_id", name=op.f("uq_leave_settings_organization_id")),
    )
    op.create_table(
        "leave_types",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("is_paid", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("has_balance", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("also_deducts_from_id", sa.Uuid(), nullable=True),
        sa.Column("day_count", sa.String(length=20), server_default="working_days", nullable=False),
        sa.Column(
            "allows_half_days", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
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
            "day_count IN ('working_days', 'calendar_days')", name=op.f("ck_leave_types_day_count")
        ),
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_leave_types_status")),
        sa.CheckConstraint(
            "also_deducts_from_id <> id", name=op.f("ck_leave_types_deducts_from_another")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_leave_types_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_leave_types_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "also_deducts_from_id"],
            ["leave_types.organization_id", "leave_types.id"],
            name=op.f("fk_leave_types_organization_id_also_deducts_from_id_leave_types"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_leave_types_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_leave_types_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leave_types")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_leave_types_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_leave_types_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_leave_types_organization_id_also_deducts_from_id"),
        "leave_types",
        ["organization_id", "also_deducts_from_id"],
        unique=False,
    )
    op.create_table(
        "leave_policies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("leave_type_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=True),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=True),
        sa.Column("accrual", sa.String(length=20), nullable=True),
        sa.Column("carryover_max_days", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("carryover_expires_after_months", sa.SmallInteger(), nullable=True),
        sa.Column("notice_days", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("backdated_days", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        sa.Column("max_days_per_request", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column(
            "available_after_months", sa.SmallInteger(), server_default=sa.text("0"), nullable=False
        ),
        sa.Column("document_after_days", sa.SmallInteger(), nullable=True),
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
            (sa.literal_column("leave_type_id"), "="),
            (sa.text("coalesce(branch_id, organization_id)"), "="),
            (sa.text("daterange(starts_on, ends_on, '[]')"), "&&"),
            using="gist",
            name="ex_leave_policies_no_overlap",
        ),
        sa.CheckConstraint(
            "accrual IN ('yearly', 'monthly')", name=op.f("ck_leave_policies_accrual")
        ),
        sa.CheckConstraint(
            "accrual IS NOT NULL"
            " OR num_nonnulls(carryover_max_days, carryover_expires_after_months) = 0",
            name=op.f("ck_leave_policies_carryover_of_a_balance"),
        ),
        sa.CheckConstraint(
            "available_after_months BETWEEN 0 AND 600",
            name=op.f("ck_leave_policies_available_after_months_range"),
        ),
        sa.CheckConstraint(
            "backdated_days BETWEEN 0 AND 365", name=op.f("ck_leave_policies_backdated_days_range")
        ),
        sa.CheckConstraint(
            "carryover_expires_after_months BETWEEN 1 AND 11",
            name=op.f("ck_leave_policies_carryover_expires_after_months_range"),
        ),
        sa.CheckConstraint(
            "carryover_max_days BETWEEN 0 AND 366",
            name=op.f("ck_leave_policies_carryover_max_days_range"),
        ),
        sa.CheckConstraint(
            "document_after_days BETWEEN 0 AND 366",
            name=op.f("ck_leave_policies_document_after_days_range"),
        ),
        sa.CheckConstraint("ends_on >= starts_on", name=op.f("ck_leave_policies_in_order")),
        sa.CheckConstraint(
            "least(notice_days, backdated_days) = 0",
            name=op.f("ck_leave_policies_notice_or_backdated"),
        ),
        sa.CheckConstraint(
            "max_days_per_request > 0", name=op.f("ck_leave_policies_max_days_per_request_positive")
        ),
        sa.CheckConstraint(
            "notice_days BETWEEN 0 AND 366", name=op.f("ck_leave_policies_notice_days_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_leave_policies_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name=op.f("fk_leave_policies_organization_id_branch_id_branches"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "leave_type_id"],
            ["leave_types.organization_id", "leave_types.id"],
            name=op.f("fk_leave_policies_organization_id_leave_type_id_leave_types"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_leave_policies_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_leave_policies_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leave_policies")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_leave_policies_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_leave_policies_organization_id_branch_id"),
        "leave_policies",
        ["organization_id", "branch_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leave_policies_organization_id_leave_type_id"),
        "leave_policies",
        ["organization_id", "leave_type_id"],
        unique=False,
    )
    op.create_table(
        "leave_policy_steps",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("leave_policy_id", sa.Uuid(), nullable=False),
        sa.Column("after_months", sa.SmallInteger(), nullable=False),
        sa.Column("days", sa.Numeric(precision=6, scale=2), nullable=False),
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
            "after_months BETWEEN 0 AND 600", name=op.f("ck_leave_policy_steps_after_months_range")
        ),
        sa.CheckConstraint("days BETWEEN 0 AND 366", name=op.f("ck_leave_policy_steps_days_range")),
        sa.ForeignKeyConstraint(
            ["organization_id", "leave_policy_id"],
            ["leave_policies.organization_id", "leave_policies.id"],
            name=op.f("fk_leave_policy_steps_organization_id_leave_policy_id_leave_policies"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_leave_policy_steps_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint(
            "leave_policy_id", "after_months", name=op.f("pk_leave_policy_steps")
        ),
    )
    op.create_index(
        op.f("ix_leave_policy_steps_organization_id_leave_policy_id"),
        "leave_policy_steps",
        ["organization_id", "leave_policy_id"],
        unique=False,
    )
    op.create_table(
        "leave_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=60), nullable=False),
        sa.Column("origin", sa.String(length=20), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("leave_type_id", sa.Uuid(), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("starts_midday", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("ends_midday", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("days", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("reason", sa.String(length=1000), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_reason", sa.String(length=1000), nullable=True),
        sa.Column("file_ids", sa.ARRAY(sa.Uuid()), server_default="{}", nullable=False),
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
            (
                sa.literal_column(
                    "int4range((starts_on - DATE '1900-01-01') * 2 + starts_midday::int,"
                    " (ends_on - DATE '1900-01-01') * 2 + 2 - ends_midday::int)"
                ),
                "&&",
            ),
            where=sa.text("status IN ('in_review', 'returned', 'approved')"),
            using="gist",
            name="ex_leave_requests_no_overlap",
        ),
        sa.CheckConstraint("origin IN ('request', 'entry')", name=op.f("ck_leave_requests_origin")),
        sa.CheckConstraint(
            "status IN ('in_review', 'approved', 'rejected', 'returned', 'cancelled')",
            name=op.f("ck_leave_requests_status"),
        ),
        sa.CheckConstraint("days >= 0", name=op.f("ck_leave_requests_days_not_negative")),
        sa.CheckConstraint(
            "ends_on > starts_on OR NOT (starts_midday AND ends_midday)",
            name=op.f("ck_leave_requests_not_empty"),
        ),
        sa.CheckConstraint("ends_on >= starts_on", name=op.f("ck_leave_requests_in_order")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_leave_requests_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_leave_requests_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "leave_type_id"],
            ["leave_types.organization_id", "leave_types.id"],
            name=op.f("fk_leave_requests_organization_id_leave_type_id_leave_types"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_leave_requests_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_leave_requests_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leave_requests")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_leave_requests_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_leave_requests_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_leave_requests_organization_id_employee_id_starts_on"),
        "leave_requests",
        ["organization_id", "employee_id", "starts_on"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leave_requests_organization_id_leave_type_id"),
        "leave_requests",
        ["organization_id", "leave_type_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leave_requests_organization_id_starts_on_ends_on"),
        "leave_requests",
        ["organization_id", "starts_on", "ends_on"],
        unique=False,
    )
    op.create_table(
        "leave_days",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("leave_request_id", sa.Uuid(), nullable=False),
        sa.Column("leave_date", sa.Date(), nullable=False),
        sa.Column("part", sa.String(length=20), nullable=False),
        sa.Column("days", sa.Numeric(precision=2, scale=1), nullable=False),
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
            "part IN ('full', 'morning', 'afternoon')", name=op.f("ck_leave_days_part")
        ),
        sa.CheckConstraint("days IN (0.5, 1)", name=op.f("ck_leave_days_half_or_whole")),
        sa.ForeignKeyConstraint(
            ["organization_id", "leave_request_id"],
            ["leave_requests.organization_id", "leave_requests.id"],
            name=op.f("fk_leave_days_organization_id_leave_request_id_leave_requests"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_leave_days_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("leave_request_id", "leave_date", name=op.f("pk_leave_days")),
    )
    op.create_index(
        op.f("ix_leave_days_organization_id_leave_request_id"),
        "leave_days",
        ["organization_id", "leave_request_id"],
        unique=False,
    )
    op.create_table(
        "leave_ledger_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("leave_type_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
        sa.Column("effective_on", sa.Date(), nullable=False),
        sa.Column("days", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("leave_request_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.String(length=1000), nullable=True),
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
            "(leave_request_id IS NOT NULL) = (kind = 'usage')",
            name=op.f("ck_leave_ledger_entries_usage_of_a_request"),
        ),
        sa.CheckConstraint(
            "(reason IS NOT NULL) = (kind = 'adjustment')",
            name=op.f("ck_leave_ledger_entries_reason_of_an_adjustment"),
        ),
        sa.CheckConstraint(
            "kind IN ('accrual', 'usage', 'expiry', 'adjustment')",
            name=op.f("ck_leave_ledger_entries_kind"),
        ),
        sa.CheckConstraint("days <> 0", name=op.f("ck_leave_ledger_entries_days_not_zero")),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_leave_ledger_entries_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_leave_ledger_entries_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "leave_request_id"],
            ["leave_requests.organization_id", "leave_requests.id"],
            name=op.f("fk_leave_ledger_entries_organization_id_leave_request_id_leave_requests"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "leave_type_id"],
            ["leave_types.organization_id", "leave_types.id"],
            name=op.f("fk_leave_ledger_entries_organization_id_leave_type_id_leave_types"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_leave_ledger_entries_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_leave_ledger_entries_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_leave_ledger_entries")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_leave_ledger_entries_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_leave_ledger_entries_organization_id_employee_id_leave_type_id_effective_on"),
        "leave_ledger_entries",
        ["organization_id", "employee_id", "leave_type_id", "effective_on"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leave_ledger_entries_organization_id_leave_request_id"),
        "leave_ledger_entries",
        ["organization_id", "leave_request_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_leave_ledger_entries_organization_id_leave_type_id"),
        "leave_ledger_entries",
        ["organization_id", "leave_type_id"],
        unique=False,
    )
    _guard_ledger()
    _seed()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_index(
        op.f("ix_leave_ledger_entries_organization_id_leave_type_id"),
        table_name="leave_ledger_entries",
    )
    op.drop_index(
        op.f("ix_leave_ledger_entries_organization_id_leave_request_id"),
        table_name="leave_ledger_entries",
    )
    op.drop_index(
        op.f("ix_leave_ledger_entries_organization_id_employee_id_leave_type_id_effective_on"),
        table_name="leave_ledger_entries",
    )
    op.drop_table("leave_ledger_entries")
    op.drop_index(op.f("ix_leave_days_organization_id_leave_request_id"), table_name="leave_days")
    op.drop_table("leave_days")
    op.drop_index(
        op.f("ix_leave_requests_organization_id_starts_on_ends_on"), table_name="leave_requests"
    )
    op.drop_index(
        op.f("ix_leave_requests_organization_id_leave_type_id"), table_name="leave_requests"
    )
    op.drop_index(
        op.f("ix_leave_requests_organization_id_employee_id_starts_on"), table_name="leave_requests"
    )
    op.drop_table("leave_requests")
    op.drop_index(
        op.f("ix_leave_policy_steps_organization_id_leave_policy_id"),
        table_name="leave_policy_steps",
    )
    op.drop_table("leave_policy_steps")
    op.drop_index(
        op.f("ix_leave_policies_organization_id_leave_type_id"), table_name="leave_policies"
    )
    op.drop_index(op.f("ix_leave_policies_organization_id_branch_id"), table_name="leave_policies")
    op.drop_table("leave_policies")
    op.drop_index(
        op.f("ix_leave_types_organization_id_also_deducts_from_id"), table_name="leave_types"
    )
    op.drop_table("leave_types")
    op.drop_table("leave_settings")
