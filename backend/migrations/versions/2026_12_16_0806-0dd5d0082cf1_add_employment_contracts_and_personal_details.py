"""Add employment contracts, personal details, and emergency contacts (P3-01, D-100).

An employee's contracts can't overlap, whatever writes them. Seeds the new permissions with their
template grants (PERMISSIONS §5.1); the data is a snapshot and never imports application code. No
employment type is built in: each organization makes its own list.

Revision ID: 0dd5d0082cf1
Revises: 4711bdc13a19
Create Date: 2026-12-16 08:06:00.848408+00:00
"""

import uuid

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0dd5d0082cf1"
down_revision: str | Sequence[str] | None = "4711bdc13a19"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# code: (English, Arabic, sensitive)
_PERMISSIONS = {
    "employees.contracts.view": (
        "View employment contracts: type, dates, probation, and notice",
        "عرض عقود العمل: النوع والتواريخ وفترة الاختبار ومهلة الإخطار",
        False,
    ),
    "employees.contracts.manage": (
        "Add, change, and remove employment contracts",
        "إضافة عقود العمل وتعديلها وحذفها",
        False,
    ),
    "employees.employment_types.manage": (
        "Manage the list of employment types",
        "إدارة قائمة أنواع التوظيف",
        False,
    ),
    "employees.personal_details.view": (
        "View employees' personal details and emergency contacts, without the national ID number",
        "عرض البيانات الشخصية للموظفين وجهات اتصال الطوارئ، دون الرقم القومي",
        True,
    ),
    "employees.personal_details.manage": (
        "Change employees' personal details, national ID, and emergency contacts",
        "تعديل البيانات الشخصية للموظفين والرقم القومي وجهات اتصال الطوارئ",
        True,
    ),
    "employees.national_id.view": (
        "See employees' national ID numbers. Each time is recorded.",
        "الاطلاع على الأرقام القومية للموظفين. تُسجَّل كل مرة.",
        True,
    ),
}
_SENSITIVE_READS = ("employees.personal_details.view", "employees.national_id.view")
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("ceo", "all", ("employees.contracts.view",)),
    ("auditor", "all", ("employees.contracts.view", *_SENSITIVE_READS)),
    ("general_manager", "organization", ("employees.contracts.view",)),
    ("hr_manager", "organization", tuple(_PERMISSIONS)),
    (
        "hr_officer",
        "organization",
        ("employees.contracts.view", "employees.contracts.manage"),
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
    op.bulk_insert(
        _permissions,
        [
            {
                "id": ids[code],
                "code": code,
                "module_id": "employees",
                "resource": code.split(".")[1],
                "action": code.split(".")[2],
                "description_en": english,
                "description_ar": arabic,
                "is_sensitive": sensitive,
                "scope_applicable": True,
            }
            for code, (english, arabic, sensitive) in _PERMISSIONS.items()
        ],
    )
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
        "employment_types",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column(
            "requires_end_date", sa.Boolean(), server_default=sa.text("false"), nullable=False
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
            "status IN ('active', 'inactive')", name=op.f("ck_employment_types_status")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_employment_types_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_employment_types_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employment_types_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_employment_types_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employment_types")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_employment_types_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_employment_types_organization_id_id")
        ),
    )
    op.create_table(
        "emergency_contacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("relationship", sa.String(length=20), nullable=False),
        sa.Column("phone", sa.String(length=30), nullable=False),
        sa.Column("other_phone", sa.String(length=30), nullable=True),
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
            "relationship IN ('spouse', 'parent', 'child', 'sibling', 'relative', 'friend', 'other')",
            name=op.f("ck_emergency_contacts_relationship"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_emergency_contacts_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_emergency_contacts_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_emergency_contacts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_emergency_contacts_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_emergency_contacts")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_emergency_contacts_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_emergency_contacts_organization_id_employee_id"),
        "emergency_contacts",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_table(
        "employee_personal_details",
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("national_id_sealed", sa.LargeBinary(), nullable=True),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("gender", sa.String(length=10), nullable=True),
        sa.Column("marital_status", sa.String(length=10), nullable=True),
        sa.Column("nationality_code", sa.CHAR(length=2), nullable=True),
        sa.Column("personal_email", sa.String(length=254), nullable=True),
        sa.Column("personal_phone", sa.String(length=30), nullable=True),
        sa.Column("home_address", sa.String(length=300), nullable=True),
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
            "gender IN ('female', 'male')", name=op.f("ck_employee_personal_details_gender")
        ),
        sa.CheckConstraint(
            "marital_status IN ('single', 'married', 'divorced', 'widowed')",
            name=op.f("ck_employee_personal_details_marital_status"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_employee_personal_details_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["nationality_code"],
            ["countries.code"],
            name=op.f("fk_employee_personal_details_nationality_code_countries"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_employee_personal_details_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employee_personal_details_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_employee_personal_details_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("employee_id", name=op.f("pk_employee_personal_details")),
    )
    op.create_index(
        op.f("ix_employee_personal_details_organization_id_employee_id"),
        "employee_personal_details",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_table(
        "employment_contracts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("employment_type_id", sa.Uuid(), nullable=False),
        sa.Column("reference", sa.String(length=50), nullable=True),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=True),
        sa.Column("ended_on", sa.Date(), nullable=True),
        sa.Column("probation_ends_on", sa.Date(), nullable=True),
        sa.Column("notice_days", sa.Integer(), nullable=True),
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
            (sa.text("daterange(starts_on, least(ends_on, ended_on), '[]')"), "&&"),
            using="gist",
            name="ex_employment_contracts_no_overlap",
        ),
        sa.CheckConstraint(
            "ended_on <= ends_on", name=op.f("ck_employment_contracts_ended_by_agreed_end")
        ),
        sa.CheckConstraint(
            "ended_on >= starts_on", name=op.f("ck_employment_contracts_ended_after_start")
        ),
        sa.CheckConstraint(
            "ends_on >= starts_on", name=op.f("ck_employment_contracts_ends_after_start")
        ),
        sa.CheckConstraint(
            "notice_days BETWEEN 0 AND 365", name=op.f("ck_employment_contracts_notice_days_range")
        ),
        sa.CheckConstraint(
            "probation_ends_on <= ends_on",
            name=op.f("ck_employment_contracts_probation_by_agreed_end"),
        ),
        sa.CheckConstraint(
            "probation_ends_on >= starts_on",
            name=op.f("ck_employment_contracts_probation_after_start"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_employment_contracts_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_employment_contracts_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employment_type_id"],
            ["employment_types.organization_id", "employment_types.id"],
            name=op.f(
                "fk_employment_contracts_organization_id_employment_type_id_employment_types"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employment_contracts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_employment_contracts_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employment_contracts")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_employment_contracts_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_employment_contracts_organization_id_employee_id"),
        "employment_contracts",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_employment_contracts_organization_id_employment_type_id"),
        "employment_contracts",
        ["organization_id", "employment_type_id"],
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
        op.f("ix_employment_contracts_organization_id_employment_type_id"),
        table_name="employment_contracts",
    )
    op.drop_index(
        op.f("ix_employment_contracts_organization_id_employee_id"),
        table_name="employment_contracts",
    )
    op.drop_table("employment_contracts")
    op.drop_index(
        op.f("ix_employee_personal_details_organization_id_employee_id"),
        table_name="employee_personal_details",
    )
    op.drop_table("employee_personal_details")
    op.drop_index(
        op.f("ix_emergency_contacts_organization_id_employee_id"), table_name="emergency_contacts"
    )
    op.drop_table("emergency_contacts")
    op.drop_table("employment_types")
