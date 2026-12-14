"""add permissions, roles, and role assignments, with the role templates

Seeds the permission catalogue as it stands at this revision and the 23 role templates of
PERMISSIONS §5 as group-wide roles, with their Phase 1 grants (D-072). Later phases add their
permissions and the templates' grants in their own data migrations (PERMISSIONS §10). The data is
a snapshot: it never imports application code.

Revision ID: 43ac4b1313a4
Revises: fe8757a6db86
Create Date: 2026-12-14 22:08:53.019654+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "43ac4b1313a4"
down_revision: str | Sequence[str] | None = "fe8757a6db86"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# (code, sensitive, scope applies, description in English, description in Arabic)
_PERMISSIONS = (
    ('users.view', False, True, 'View user accounts', 'عرض حسابات المستخدمين'),
    ('users.create', False, True, 'Create user accounts with an initial password', 'إنشاء حسابات المستخدمين بكلمة مرور أولية'),
    ('users.update', False, True, 'Update user accounts: email, name, phone, language, time zone', 'تعديل حسابات المستخدمين: البريد الإلكتروني والاسم والهاتف واللغة والمنطقة الزمنية'),
    ('users.suspend', False, True, 'Suspend and reactivate user accounts; suspending ends their sessions', 'إيقاف حسابات المستخدمين وإعادة تفعيلها؛ ويُنهي الإيقاف جلساتهم'),
    ('users.unlock', False, True, 'Clear a temporary sign-in lock', 'رفع القفل المؤقت لتسجيل الدخول'),
    ('users.sessions.revoke', False, True, "End another user's sessions", 'إنهاء جلسات مستخدم آخر'),
    ('users.reset_mfa', True, True, "Turn off another user's two-step verification, for example after a lost phone", 'إيقاف التحقق بخطوتين لمستخدم آخر، مثلًا بعد فقدان هاتفه'),
    ('organizations.view', False, True, 'View the organization structure: companies, branches, departments, teams, positions', 'عرض الهيكل التنظيمي: الشركات والفروع والإدارات والفرق والمسميات الوظيفية'),
    ('organizations.create', False, True, 'Create companies and legal entities (group-wide scope only)', 'إنشاء الشركات والكيانات القانونية (بنطاق المجموعة فقط)'),
    ('organizations.update', False, True, 'Update companies and legal entities', 'تعديل الشركات والكيانات القانونية'),
    ('organizations.branches.manage', False, True, 'Create, update, deactivate, and delete branches', 'إنشاء الفروع وتعديلها وإلغاء تفعيلها وحذفها'),
    ('organizations.departments.manage', False, True, 'Create, update, move, and deactivate departments', 'إنشاء الإدارات وتعديلها ونقلها وإلغاء تفعيلها'),
    ('organizations.teams.manage', False, True, 'Create, update, deactivate, and delete teams', 'إنشاء الفرق وتعديلها وإلغاء تفعيلها وحذفها'),
    ('organizations.positions.manage', False, True, 'Create, update, deactivate, and delete job positions', 'إنشاء المسميات الوظيفية وتعديلها وإلغاء تفعيلها وحذفها'),
    ('access.permissions.view', False, False, 'View the permission catalogue', 'عرض قائمة الصلاحيات'),
    ('access.roles.view', False, False, 'View roles and the permissions they grant', 'عرض الأدوار والصلاحيات التي تمنحها'),
    ('access.roles.create', False, True, 'Create custom roles', 'إنشاء أدوار مخصصة'),
    ('access.roles.update', False, True, 'Change roles: names, two-step verification requirement, permissions', 'تعديل الأدوار: الأسماء ومتطلب التحقق بخطوتين والصلاحيات'),
    ('access.roles.delete', False, True, 'Delete custom roles that were never assigned', 'حذف الأدوار المخصصة التي لم تُسنَد قط'),
    ('access.assignments.view', False, True, 'View who holds which role, and where', 'عرض من يحمل كل دور وفي أي نطاق'),
    ('access.assignments.manage', True, True, 'Assign and revoke roles, never to yourself', 'إسناد الأدوار وسحبها، دون الإسناد إلى نفسك'),
    ('employees.directory.view', False, True, 'View the employee directory: names, positions, departments, work contacts', 'عرض دليل الموظفين: الأسماء والمسميات الوظيفية والإدارات وبيانات التواصل في العمل'),
    ('employees.view', False, True, 'View full employee records, including placement and status', 'عرض سجلات الموظفين كاملة، بما فيها مواقعهم في الهيكل وحالاتهم'),
    ('employees.create', False, True, 'Create employee records', 'إنشاء سجلات الموظفين'),
    ('employees.update', False, True, 'Update employee records: placement, manager, head and lead flags, status', 'تعديل سجلات الموظفين: الموقع في الهيكل والمدير ورئاسة الإدارة وقيادة الفريق والحالة'),
    ('employees.delete', False, True, 'Delete employee records that nothing refers to', 'حذف سجلات الموظفين غير المرتبطة بأي سجل آخر'),
)

_ORG, _ALL, _DEPT, _BRANCH = "organization", "all", "department", "branch"
_USERS_ADMIN = (
    "users.view",
    "users.create",
    "users.update",
    "users.suspend",
    "users.unlock",
    "users.sessions.revoke",
    "users.reset_mfa",
)
_ACCESS_READ = ("access.permissions.view", "access.roles.view", "access.assignments.view")
_STRUCTURE_ADMIN = (
    "organizations.view",
    "organizations.update",
    "organizations.branches.manage",
    "organizations.departments.manage",
    "organizations.teams.manage",
    "organizations.positions.manage",
)


def _at(scope: str, *codes: str) -> dict[str, str]:
    return dict.fromkeys(codes, scope)


# (code, English name, Arabic name, requires MFA, user type, Phase 1 grants). MFA follows
# SECURITY §3.7: required for the platform, executive, HR, finance, and audit roles.
_TEMPLATES: tuple[tuple[str, str, str, bool, str, dict[str, str]], ...] = (
    ("super_admin", "Super admin", "مسؤول عام للنظام", True, "internal", {}),
    (
        "ceo",
        "Chief executive officer",
        "الرئيس التنفيذي",
        True,
        "internal",
        _at(_ALL, "users.view", "organizations.view", "employees.directory.view", "employees.view"),
    ),
    (
        "general_manager",
        "General manager",
        "المدير العام",
        True,
        "internal",
        _at(
            _ORG,
            "users.view",
            *_ACCESS_READ,
            "organizations.view",
            "employees.directory.view",
            "employees.view",
        ),
    ),
    (
        "department_manager",
        "Department manager",
        "مدير إدارة",
        False,
        "internal",
        _at(_DEPT, "users.view", "organizations.view", "employees.view"),
    ),
    (
        "hr_manager",
        "HR manager",
        "مدير الموارد البشرية",
        True,
        "internal",
        _at(
            _ORG,
            "users.view",
            "users.create",
            "users.update",
            *_ACCESS_READ,
            *_STRUCTURE_ADMIN,
            "employees.directory.view",
            "employees.view",
            "employees.create",
            "employees.update",
            "employees.delete",
        ),
    ),
    (
        "hr_officer",
        "HR officer",
        "أخصائي موارد بشرية",
        True,
        "internal",
        _at(
            _ORG,
            "users.view",
            "organizations.view",
            "employees.directory.view",
            "employees.view",
            "employees.create",
            "employees.update",
        ),
    ),
    (
        "finance_manager",
        "Finance manager",
        "المدير المالي",
        True,
        "internal",
        _at(_ORG, "users.view", "organizations.view", "employees.directory.view"),
    ),
    ("accountant", "Accountant", "محاسب", True, "internal", _at(_ORG, "organizations.view")),
    (
        "sales_manager",
        "Sales manager",
        "مدير المبيعات",
        False,
        "internal",
        _at(_ORG, "users.view", "organizations.view"),
    ),
    (
        "sales_engineer",
        "Sales engineer",
        "مهندس مبيعات",
        False,
        "internal",
        _at(_ORG, "organizations.view"),
    ),
    (
        "project_manager",
        "Project manager",
        "مدير مشروع",
        False,
        "internal",
        _at(_ORG, "organizations.view"),
    ),
    (
        "project_engineer",
        "Project engineer",
        "مهندس مشروع",
        False,
        "internal",
        _at(_ORG, "organizations.view"),
    ),
    (
        "site_engineer",
        "Site engineer",
        "مهندس موقع",
        False,
        "internal",
        _at(_ORG, "organizations.view"),
    ),
    (
        "procurement_manager",
        "Procurement manager",
        "مدير المشتريات",
        False,
        "internal",
        _at(_ORG, "organizations.view"),
    ),
    (
        "purchasing_officer",
        "Purchasing officer",
        "مسؤول مشتريات",
        False,
        "internal",
        _at(_ORG, "organizations.view"),
    ),
    (
        "warehouse_manager",
        "Warehouse manager",
        "مدير المخازن",
        False,
        "internal",
        _at(_BRANCH, "organizations.view"),
    ),
    (
        "warehouse_keeper",
        "Warehouse keeper",
        "أمين مخزن",
        False,
        "internal",
        _at(_BRANCH, "organizations.view"),
    ),
    (
        "maintenance_engineer",
        "Maintenance engineer",
        "مهندس صيانة",
        False,
        "internal",
        _at(_ORG, "organizations.view"),
    ),
    (
        "it_admin",
        "IT administrator",
        "مسؤول تقنية المعلومات",
        True,
        "internal",
        _at(
            _ORG,
            *_USERS_ADMIN,
            *_ACCESS_READ,
            "access.roles.update",
            "access.assignments.manage",
            "organizations.view",
            "employees.directory.view",
        ),
    ),
    (
        "employee",
        "Employee",
        "موظف",
        False,
        "internal",
        _at(_ORG, "organizations.view", "employees.directory.view"),
    ),
    (
        "auditor",
        "Auditor",
        "مراجع",
        True,
        "internal",
        _at(
            _ALL,
            "users.view",
            *_ACCESS_READ,
            "organizations.view",
            "employees.directory.view",
            "employees.view",
        ),
    ),
    ("external_customer", "Customer (portal)", "عميل (البوابة)", False, "external_customer", {}),
    ("external_supplier", "Supplier (portal)", "مورّد (البوابة)", False, "external_supplier", {}),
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
_roles = sa.table(
    "roles",
    sa.column("id", sa.Uuid),
    sa.column("code", sa.String),
    sa.column("name_en", sa.String),
    sa.column("name_ar", sa.String),
    sa.column("template_code", sa.String),
    sa.column("is_system", sa.Boolean),
    sa.column("requires_mfa", sa.Boolean),
    sa.column("user_type", sa.String),
)
_role_permissions = sa.table(
    "role_permissions",
    sa.column("role_id", sa.Uuid),
    sa.column("permission_id", sa.Uuid),
    sa.column("data_scope", sa.String),
)


def _seed() -> None:
    permission_ids = {code: uuid.uuid7() for code, *_ in _PERMISSIONS}
    rows = []
    for code, sensitive, scoped, description_en, description_ar in _PERMISSIONS:
        module_id, *middle, action = code.split(".")
        rows.append(
            {
                "id": permission_ids[code],
                "code": code,
                "module_id": module_id,
                "resource": middle[0] if middle else None,
                "action": action,
                "description_en": description_en,
                "description_ar": description_ar,
                "is_sensitive": sensitive,
                "scope_applicable": scoped,
            }
        )
    op.bulk_insert(_permissions, rows)
    roles, grants = [], []
    for code, name_en, name_ar, requires_mfa, user_type, granted in _TEMPLATES:
        role_id = uuid.uuid7()
        system = code == "super_admin"
        roles.append(
            {
                "id": role_id,
                "code": code,
                "name_en": name_en,
                "name_ar": name_ar,
                "template_code": code,
                "is_system": system,
                "requires_mfa": requires_mfa,
                "user_type": user_type,
            }
        )
        scopes = dict.fromkeys(permission_ids, _ALL) if system else granted
        grants += [
            {"role_id": role_id, "permission_id": permission_ids[permission], "data_scope": scope}
            for permission, scope in scopes.items()
        ]
    op.bulk_insert(_roles, roles)
    op.bulk_insert(_role_permissions, grants)


def upgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table(
        "permissions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=100), nullable=False),
        sa.Column("module_id", sa.String(length=50), nullable=False),
        sa.Column("resource", sa.String(length=50), nullable=True),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("description_en", sa.Text(), nullable=False),
        sa.Column("description_ar", sa.Text(), nullable=False),
        sa.Column("is_sensitive", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("scope_applicable", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("deprecated_at", sa.DateTime(timezone=True), nullable=True),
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
            "code ~ '^[a-z][a-z0-9_]*(\\.[a-z][a-z0-9_]*){1,2}$'",
            name=op.f("ck_permissions_code_format"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_permissions")),
        sa.UniqueConstraint("code", name=op.f("uq_permissions_code")),
    )
    op.create_table(
        "roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("template_code", sa.String(length=60), nullable=True),
        sa.Column("is_system", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("requires_mfa", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("user_type", sa.String(length=30), server_default="internal", nullable=False),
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
        sa.CheckConstraint("code ~ '^[a-z][a-z0-9_]{1,59}$'", name=op.f("ck_roles_code_format")),
        sa.CheckConstraint(
            "user_type IN ('internal', 'external_customer', 'external_supplier', 'service')",
            name=op.f("ck_roles_user_type"),
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_roles_name_present")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_roles_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_roles_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_roles_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
        sa.UniqueConstraint(
            "organization_id",
            "code",
            name=op.f("uq_roles_organization_id_code"),
            postgresql_nulls_not_distinct=True,
        ),
    )
    op.create_table(
        "role_assignments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.Column("scope_type", sa.String(length=20), nullable=False),
        sa.Column("scope_id", sa.Uuid(), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_id", sa.Uuid(), nullable=True),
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
            "(scope_type = 'organization') = (scope_id IS NULL)",
            name=op.f("ck_role_assignments_scope_id_matches_type"),
        ),
        sa.CheckConstraint(
            "scope_type IN ('organization', 'branch', 'department', 'project')",
            name=op.f("ck_role_assignments_scope_type"),
        ),
        sa.CheckConstraint(
            "valid_from IS NULL OR valid_until IS NULL OR valid_until >= valid_from",
            name=op.f("ck_role_assignments_validity_order"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_role_assignments_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_role_assignments_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["revoked_by_id"], ["users.id"], name=op.f("fk_role_assignments_revoked_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["role_id"], ["roles.id"], name=op.f("fk_role_assignments_role_id_roles")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_role_assignments_updated_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_role_assignments_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_role_assignments")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_role_assignments_organization_id_id")
        ),
    )
    op.create_index(
        "ix_role_assignments_organization_id_user_id",
        "role_assignments",
        ["organization_id", "user_id"],
        unique=False,
    )
    op.create_index("ix_role_assignments_role_id", "role_assignments", ["role_id"], unique=False)
    op.create_index(
        "uq_role_assignments_active",
        "role_assignments",
        ["user_id", "role_id", "organization_id", "scope_type", "scope_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
        postgresql_nulls_not_distinct=True,
    )
    op.create_table(
        "role_permissions",
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.Column("permission_id", sa.Uuid(), nullable=False),
        sa.Column("data_scope", sa.String(length=20), nullable=False),
        sa.CheckConstraint(
            "data_scope IN ('own', 'team', 'project', 'department', 'branch', 'organization', 'all')",
            name=op.f("ck_role_permissions_data_scope"),
        ),
        sa.ForeignKeyConstraint(
            ["permission_id"],
            ["permissions.id"],
            name=op.f("fk_role_permissions_permission_id_permissions"),
        ),
        sa.ForeignKeyConstraint(
            ["role_id"],
            ["roles.id"],
            name=op.f("fk_role_permissions_role_id_roles"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("role_id", "permission_id", name=op.f("pk_role_permissions")),
    )
    op.create_index(
        "ix_role_permissions_permission_id", "role_permissions", ["permission_id"], unique=False
    )
    # ### end Alembic commands ###
    _seed()


def downgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_index("ix_role_permissions_permission_id", table_name="role_permissions")
    op.drop_table("role_permissions")
    op.drop_index(
        "uq_role_assignments_active",
        table_name="role_assignments",
        postgresql_where=sa.text("revoked_at IS NULL"),
        postgresql_nulls_not_distinct=True,
    )
    op.drop_index("ix_role_assignments_role_id", table_name="role_assignments")
    op.drop_index("ix_role_assignments_organization_id_user_id", table_name="role_assignments")
    op.drop_table("role_assignments")
    op.drop_table("roles")
    op.drop_table("permissions")
    # ### end Alembic commands ###
