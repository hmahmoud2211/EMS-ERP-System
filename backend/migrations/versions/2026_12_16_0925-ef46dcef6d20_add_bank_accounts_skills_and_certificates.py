"""Add bank accounts, qualifications, certificates, experience, skills, and papers (P3-02, D-101).

An employee has one primary bank account at most, whatever writes them. Contracts and certificates
get files, and reminders before they end. Seeds the new permissions with their template grants
(PERMISSIONS §5.1), and says what `employees.update` now covers; the data is a snapshot and never
imports application code. No skill is built in: each organization makes its own list.

Revision ID: ef46dcef6d20
Revises: 0dd5d0082cf1
Create Date: 2026-12-16 09:25:57.353666+00:00
"""

import uuid

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "ef46dcef6d20"
down_revision: str | Sequence[str] | None = "0dd5d0082cf1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# code: (English, Arabic, sensitive)
_PERMISSIONS = {
    "employees.skills.manage": (
        "Manage the list of specializations and skills",
        "إدارة قائمة التخصصات والمهارات",
        False,
    ),
    "employees.bank_accounts.view": (
        "View employees' bank accounts, and see an account's number. Each time is recorded.",
        "عرض الحسابات البنكية للموظفين والاطلاع على رقم الحساب. تُسجَّل كل مرة.",
        True,
    ),
    "employees.bank_accounts.manage": (
        "Add, change, and remove employees' bank accounts",
        "إضافة الحسابات البنكية للموظفين وتعديلها وحذفها",
        True,
    ),
}
_GRANTS = (
    ("super_admin", "all", tuple(_PERMISSIONS)),
    ("auditor", "all", ("employees.bank_accounts.view",)),
    ("hr_manager", "organization", tuple(_PERMISSIONS)),
)
# code: (English, Arabic), before and after.
_OLD_DESCRIPTIONS = {
    "employees.view": (
        "View full employee records, including placement and status",
        "عرض سجلات الموظفين كاملة، بما فيها مواقعهم في الهيكل وحالاتهم",
    ),
    "employees.update": (
        "Update employee records: placement, manager, head and lead flags, status",
        "تعديل سجلات الموظفين: الموقع في الهيكل والمدير ورئاسة الإدارة وقيادة الفريق والحالة",
    ),
}
_NEW_DESCRIPTIONS = {
    "employees.view": (
        "View full employee records: placement, status, qualifications, certificates,"
        " experience, and skills",
        "عرض سجلات الموظفين كاملة: مواقعهم في الهيكل وحالاتهم ومؤهلاتهم وشهاداتهم وخبراتهم ومهاراتهم",
    ),
    "employees.update": (
        "Update employee records: placement, manager, head and lead flags, status, photo,"
        " qualifications, certificates, experience, and skills",
        "تعديل سجلات الموظفين: الموقع في الهيكل والمدير ورئاسة الإدارة وقيادة الفريق والحالة"
        " والصورة والمؤهلات والشهادات والخبرات والمهارات",
    ),
}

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


def _describe(descriptions: dict[str, tuple[str, str]]) -> None:
    for code, (english, arabic) in descriptions.items():
        op.execute(
            sa.update(_permissions)
            .where(_permissions.c.code == code)
            .values(description_en=english, description_ar=arabic)
        )



def upgrade() -> None:
    op.create_table(
        "skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("kind", sa.String(length=20), nullable=False),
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
        sa.CheckConstraint("kind IN ('specialization', 'skill')", name=op.f("ck_skills_kind")),
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_skills_status")),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_skills_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_skills_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_skills_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_skills_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_skills")),
        sa.UniqueConstraint("organization_id", "code", name=op.f("uq_skills_organization_id_code")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_skills_organization_id_id")),
    )
    op.create_table(
        "employee_bank_accounts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("bank_name", sa.String(length=200), nullable=False),
        sa.Column("holder_name", sa.String(length=200), nullable=False),
        sa.Column("number_type", sa.String(length=10), nullable=False),
        sa.Column("number_sealed", sa.LargeBinary(), nullable=False),
        sa.Column("number_ending", sa.String(length=4), nullable=True),
        sa.Column("swift_code", sa.String(length=11), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
        sa.Column("is_primary", sa.Boolean(), server_default=sa.text("false"), nullable=False),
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
            "number_type IN ('iban', 'local')", name=op.f("ck_employee_bank_accounts_number_type")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_employee_bank_accounts_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_employee_bank_accounts_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_employee_bank_accounts_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employee_bank_accounts_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_employee_bank_accounts_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employee_bank_accounts")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_employee_bank_accounts_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_employee_bank_accounts_organization_id_employee_id"),
        "employee_bank_accounts",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_index(
        "uq_employee_bank_accounts_primary",
        "employee_bank_accounts",
        ["employee_id"],
        unique=True,
        postgresql_where=sa.text("is_primary"),
    )
    op.create_table(
        "employee_certifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("issuer", sa.String(length=200), nullable=True),
        sa.Column("credential_number", sa.String(length=50), nullable=True),
        sa.Column("issued_on", sa.Date(), nullable=True),
        sa.Column("expires_on", sa.Date(), nullable=True),
        sa.Column("reminded_for", sa.Date(), nullable=True),
        sa.Column("remind_days_before", sa.SmallInteger(), server_default="30", nullable=False),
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
        sa.CheckConstraint(
            "expires_on >= issued_on", name=op.f("ck_employee_certifications_expires_after_issue")
        ),
        sa.CheckConstraint(
            "remind_days_before BETWEEN 0 AND 365",
            name=op.f("ck_employee_certifications_remind_days_before_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_employee_certifications_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_employee_certifications_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employee_certifications_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_employee_certifications_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employee_certifications")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_employee_certifications_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_employee_certifications_organization_id_employee_id"),
        "employee_certifications",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_table(
        "employee_experiences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("employer", sa.String(length=200), nullable=False),
        sa.Column("job_title", sa.String(length=200), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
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
            "char_length(summary) <= 1000", name=op.f("ck_employee_experiences_summary_length")
        ),
        sa.CheckConstraint(
            "ends_on >= starts_on", name=op.f("ck_employee_experiences_ends_after_start")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_employee_experiences_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_employee_experiences_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employee_experiences_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_employee_experiences_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employee_experiences")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_employee_experiences_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_employee_experiences_organization_id_employee_id"),
        "employee_experiences",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_table(
        "employee_qualifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("level", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("institution", sa.String(length=200), nullable=True),
        sa.Column("completed_year", sa.SmallInteger(), nullable=True),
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
        sa.CheckConstraint(
            "level IN ('secondary', 'diploma', 'bachelor', 'master', 'doctorate', 'other')",
            name=op.f("ck_employee_qualifications_level"),
        ),
        sa.CheckConstraint(
            "completed_year BETWEEN 1950 AND 2100",
            name=op.f("ck_employee_qualifications_completed_year_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_employee_qualifications_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_employee_qualifications_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employee_qualifications_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_employee_qualifications_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employee_qualifications")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_employee_qualifications_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_employee_qualifications_organization_id_employee_id"),
        "employee_qualifications",
        ["organization_id", "employee_id"],
        unique=False,
    )
    op.create_table(
        "employee_skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("level", sa.String(length=20), nullable=True),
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
            "level IN ('basic', 'intermediate', 'advanced', 'expert')",
            name=op.f("ck_employee_skills_level"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_employee_skills_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_employee_skills_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "skill_id"],
            ["skills.organization_id", "skills.id"],
            name=op.f("fk_employee_skills_organization_id_skill_id_skills"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_employee_skills_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_employee_skills_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employee_skills")),
        sa.UniqueConstraint(
            "organization_id",
            "employee_id",
            "skill_id",
            name=op.f("uq_employee_skills_organization_id_employee_id_skill_id"),
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_employee_skills_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_employee_skills_organization_id_skill_id"),
        "employee_skills",
        ["organization_id", "skill_id"],
        unique=False,
    )
    op.add_column("employees", sa.Column("photo_file_id", sa.Uuid(), nullable=True))
    op.create_unique_constraint(op.f("uq_employees_photo_file_id"), "employees", ["photo_file_id"])
    op.create_foreign_key(
        op.f("fk_employees_organization_id_photo_file_id_stored_files"),
        "employees",
        "stored_files",
        ["organization_id", "photo_file_id"],
        ["organization_id", "id"],
    )
    op.add_column("employment_contracts", sa.Column("end_reminded_for", sa.Date(), nullable=True))
    op.add_column(
        "employment_contracts", sa.Column("probation_reminded_for", sa.Date(), nullable=True)
    )
    op.add_column(
        "employment_contracts",
        sa.Column("remind_days_before", sa.SmallInteger(), server_default="30", nullable=False),
    )
    op.add_column(
        "employment_contracts",
        sa.Column("file_ids", sa.ARRAY(sa.Uuid()), server_default="{}", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_employment_contracts_remind_days_before_range"),
        "employment_contracts",
        "remind_days_before BETWEEN 0 AND 365",
    )
    _seed()
    _describe(_NEW_DESCRIPTIONS)


def downgrade() -> None:
    _describe(_OLD_DESCRIPTIONS)
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    op.drop_constraint(
        op.f("ck_employment_contracts_remind_days_before_range"),
        "employment_contracts",
        type_="check",
    )
    op.drop_column("employment_contracts", "file_ids")
    op.drop_column("employment_contracts", "remind_days_before")
    op.drop_column("employment_contracts", "probation_reminded_for")
    op.drop_column("employment_contracts", "end_reminded_for")
    op.drop_constraint(
        op.f("fk_employees_organization_id_photo_file_id_stored_files"),
        "employees",
        type_="foreignkey",
    )
    op.drop_constraint(op.f("uq_employees_photo_file_id"), "employees", type_="unique")
    op.drop_column("employees", "photo_file_id")
    op.drop_index(op.f("ix_employee_skills_organization_id_skill_id"), table_name="employee_skills")
    op.drop_table("employee_skills")
    op.drop_index(
        op.f("ix_employee_qualifications_organization_id_employee_id"),
        table_name="employee_qualifications",
    )
    op.drop_table("employee_qualifications")
    op.drop_index(
        op.f("ix_employee_experiences_organization_id_employee_id"),
        table_name="employee_experiences",
    )
    op.drop_table("employee_experiences")
    op.drop_index(
        op.f("ix_employee_certifications_organization_id_employee_id"),
        table_name="employee_certifications",
    )
    op.drop_table("employee_certifications")
    op.drop_index(
        "uq_employee_bank_accounts_primary",
        table_name="employee_bank_accounts",
        postgresql_where=sa.text("is_primary"),
    )
    op.drop_index(
        op.f("ix_employee_bank_accounts_organization_id_employee_id"),
        table_name="employee_bank_accounts",
    )
    op.drop_table("employee_bank_accounts")
    op.drop_table("skills")
