"""add projects

Revision ID: 6c7c59af59f8
Revises: 95a2ec6f84b2
Create Date: 2026-12-27 11:34:38.994178+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = "6c7c59af59f8"
down_revision: str | Sequence[str] | None = "95a2ec6f84b2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


# The permissions, their default grants, and the types of projects as they were when this migration
# was written: later changes come with migrations of their own.
_PERMISSIONS = {
    "projects.view": (
        "View projects and who works on them",
        "عرض المشروعات ومن يعمل بها",
    ),
    "projects.create": (
        "Start projects from signed contracts",
        "بدء مشروعات من العقود الموقّعة",
    ),
    "projects.update": (
        "Change projects, their manager, progress, and documents, and start, hold, complete, close, or cancel them",
        "تعديل المشروعات ومديرها ونسبة إنجازها ومستنداتها، وبدؤها أو إيقافها مؤقتاً أو إتمامها أو إغلاقها أو إلغاؤها",
    ),
    "projects.delete": (
        "Delete projects still in planning",
        "حذف المشروعات التي ما زالت في مرحلة التخطيط",
    ),
    "projects.members.manage": (
        "Choose who works on projects",
        "تحديد من يعمل بالمشروعات",
    ),
    "projects.costs.view": (
        "See what projects are worth and what they cost",
        "عرض قيمة المشروعات وتكلفتها",
    ),
    "projects.categories.manage": (
        "Set up the types of projects",
        "إعداد أنواع المشروعات",
    ),
}
_SENSITIVE = frozenset({"projects.costs.view"})
_ALL = tuple(_PERMISSIONS)
_VIEW, _CREATE, _UPDATE, _DELETE, _MEMBERS, _COSTS, _CATEGORIES = _ALL
# As in the role matrix (PERMISSIONS §6.3, D-135). The `project` scope reaches the projects somebody
# manages or is a member of.
_GRANTS = (
    ("super_admin", "all", _ALL),
    ("ceo", "all", (_VIEW, _COSTS)),
    ("auditor", "all", (_VIEW, _COSTS)),
    ("general_manager", "organization", (_VIEW, _COSTS)),
    ("department_manager", "department", (_VIEW,)),
    ("finance_manager", "organization", (_VIEW, _COSTS)),
    ("accountant", "organization", (_VIEW, _COSTS)),
    ("sales_manager", "organization", (_VIEW,)),
    ("sales_engineer", "own", (_VIEW,)),
    ("procurement_manager", "organization", (_VIEW,)),
    ("purchasing_officer", "organization", (_VIEW,)),
    ("warehouse_manager", "branch", (_VIEW,)),
    ("project_manager", "project", (_VIEW, _CREATE, _UPDATE, _MEMBERS, _COSTS)),
    ("project_engineer", "project", (_VIEW,)),
    ("site_engineer", "project", (_VIEW,)),
    ("maintenance_engineer", "project", (_VIEW,)),
    ("employee", "project", (_VIEW,)),
)
# What an organization starts with (requirements §13).
_CATEGORIES_OF_WORK = (
    ("BMS", "Building management systems", "أنظمة إدارة المباني"),
    ("SCADA", "SCADA", "أنظمة سكادا"),
    ("WATER", "Water and wastewater", "المياه والصرف الصحي"),
    ("AUTOMATION", "Industrial automation", "الأتمتة الصناعية"),
    ("ELECTRICAL", "Electrical systems", "الأنظمة الكهربائية"),
    ("IOT", "Internet of things", "إنترنت الأشياء"),
    ("AI", "Artificial intelligence", "الذكاء الاصطناعي"),
    ("DIGITAL-TWIN", "Digital twin", "التوأم الرقمي"),
    ("DATA-CENTER", "Data center", "مراكز البيانات"),
    ("SOFTWARE", "Software development", "تطوير البرمجيات"),
    ("MAINTENANCE", "Maintenance", "الصيانة"),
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
_project_categories = sa.table(
    "project_categories",
    sa.column("id", sa.Uuid),
    sa.column("organization_id", sa.Uuid),
    sa.column("code", sa.String),
    sa.column("name_en", sa.String),
    sa.column("name_ar", sa.String),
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


def _set_up_categories() -> None:
    """Of the organizations there are. A new one gets its own when it is created."""
    for organization_id in op.get_bind().execute(sa.text("SELECT id FROM organizations")).scalars():
        op.bulk_insert(
            _project_categories,
            [
                {
                    "id": uuid.uuid7(),
                    "organization_id": organization_id,
                    "code": code,
                    "name_en": english,
                    "name_ar": arabic,
                }
                for code, english, arabic in _CATEGORIES_OF_WORK
            ],
        )


def upgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table(
        "project_categories",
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
            "status IN ('active', 'inactive')", name=op.f("ck_project_categories_status")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_project_categories_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_project_categories_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_project_categories_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_project_categories_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_project_categories")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_project_categories_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_project_categories_organization_id_id")
        ),
    )
    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("contract_id", sa.Uuid(), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("category_id", sa.Uuid(), nullable=False),
        sa.Column("manager_user_id", sa.Uuid(), nullable=False),
        sa.Column("department_id", sa.Uuid(), nullable=False),
        sa.Column("branch_id", sa.Uuid(), nullable=True),
        sa.Column("location", sa.String(length=300), nullable=True),
        sa.Column("priority", sa.String(length=20), server_default="normal", nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=True),
        sa.Column("due_on", sa.Date(), nullable=True),
        sa.Column("completion_percent", sa.SmallInteger(), server_default="0", nullable=False),
        sa.Column("status", sa.String(length=20), server_default="planning", nullable=False),
        sa.Column("started_on", sa.Date(), nullable=True),
        sa.Column("completed_on", sa.Date(), nullable=True),
        sa.Column("closed_on", sa.Date(), nullable=True),
        sa.Column("cancelled_on", sa.Date(), nullable=True),
        sa.Column("status_reason", sa.String(length=1000), nullable=True),
        sa.Column("analytic_account_id", sa.Uuid(), nullable=False),
        sa.Column(
            "search_text",
            sa.Text(),
            sa.Computed(
                "normalize_search(coalesce(number, '') || ' ' || coalesce(name, '') || ' ' || coalesce(location, ''))",
                persisted=True,
            ),
            nullable=False,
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
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.CheckConstraint(
            "(status = 'cancelled') = (cancelled_on IS NOT NULL)",
            name=op.f("ck_projects_cancelled_has_day"),
        ),
        sa.CheckConstraint(
            "(status = 'closed') = (closed_on IS NOT NULL)", name=op.f("ck_projects_closed_has_day")
        ),
        sa.CheckConstraint(
            "(status IN ('completed', 'closed')) = (completed_on IS NOT NULL)",
            name=op.f("ck_projects_completed_has_day"),
        ),
        sa.CheckConstraint(
            "(status IN ('on_hold', 'cancelled')) = (status_reason IS NOT NULL)",
            name=op.f("ck_projects_stopped_has_reason"),
        ),
        sa.CheckConstraint(
            "priority IN ('low', 'normal', 'high', 'urgent')", name=op.f("ck_projects_priority")
        ),
        sa.CheckConstraint(
            "status IN ('planning', 'active', 'on_hold', 'completed', 'closed', 'cancelled')",
            name=op.f("ck_projects_status"),
        ),
        sa.CheckConstraint(
            "status NOT IN ('active', 'on_hold', 'completed', 'closed') OR started_on IS NOT NULL",
            name=op.f("ck_projects_started_has_day"),
        ),
        sa.CheckConstraint(
            "status NOT IN ('completed', 'closed') OR completion_percent = 100",
            name=op.f("ck_projects_completed_is_whole"),
        ),
        sa.CheckConstraint(
            "char_length(description) <= 4000", name=op.f("ck_projects_description_length")
        ),
        sa.CheckConstraint(
            "completion_percent BETWEEN 0 AND 100",
            name=op.f("ck_projects_completion_percent_range"),
        ),
        sa.CheckConstraint("starts_on <= due_on", name=op.f("ck_projects_starts_before_it_is_due")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_projects_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["manager_user_id"], ["users.id"], name=op.f("fk_projects_manager_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "analytic_account_id"],
            ["analytic_accounts.organization_id", "analytic_accounts.id"],
            name=op.f("fk_projects_organization_id_analytic_account_id_analytic_accounts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "branch_id"],
            ["branches.organization_id", "branches.id"],
            name=op.f("fk_projects_organization_id_branch_id_branches"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "category_id"],
            ["project_categories.organization_id", "project_categories.id"],
            name=op.f("fk_projects_organization_id_category_id_project_categories"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "contract_id"],
            ["contracts.organization_id", "contracts.id"],
            name=op.f("fk_projects_organization_id_contract_id_contracts"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name=op.f("fk_projects_organization_id_customer_id_customers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "department_id"],
            ["departments.organization_id", "departments.id"],
            name=op.f("fk_projects_organization_id_department_id_departments"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_projects_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_projects_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_projects")),
        sa.UniqueConstraint(
            "organization_id", "contract_id", name=op.f("uq_projects_organization_id_contract_id")
        ),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_projects_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_projects_organization_id_number")
        ),
    )
    op.create_index(
        op.f("ix_projects_organization_id_branch_id"),
        "projects",
        ["organization_id", "branch_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_projects_organization_id_category_id"),
        "projects",
        ["organization_id", "category_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_projects_organization_id_customer_id"),
        "projects",
        ["organization_id", "customer_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_projects_organization_id_department_id"),
        "projects",
        ["organization_id", "department_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_projects_organization_id_manager_user_id_status"),
        "projects",
        ["organization_id", "manager_user_id", "status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_projects_organization_id_status_due_on"),
        "projects",
        ["organization_id", "status", "due_on"],
        unique=False,
    )
    op.create_index(
        op.f("ix_projects_search_text"),
        "projects",
        ["search_text"],
        unique=False,
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.create_table(
        "project_members",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("employee_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=100), nullable=True),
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
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_project_members_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "employee_id"],
            ["employees.organization_id", "employees.id"],
            name=op.f("fk_project_members_organization_id_employee_id_employees"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "project_id"],
            ["projects.organization_id", "projects.id"],
            name=op.f("fk_project_members_organization_id_project_id_projects"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_project_members_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_project_members_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_project_members")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_project_members_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id",
            "project_id",
            "employee_id",
            name=op.f("uq_project_members_organization_id_project_id_employee_id"),
        ),
    )
    op.create_index(
        op.f("ix_project_members_organization_id_employee_id"),
        "project_members",
        ["organization_id", "employee_id"],
        unique=False,
    )
    # ### end Alembic commands ###
    _seed()
    _set_up_categories()


def downgrade() -> None:
    codes = ", ".join(f"'{code}'" for code in _PERMISSIONS)
    op.execute(
        "DELETE FROM role_permissions WHERE permission_id IN"
        f" (SELECT id FROM permissions WHERE code IN ({codes}))"
    )
    op.execute(f"DELETE FROM permissions WHERE code IN ({codes})")
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_index(
        op.f("ix_project_members_organization_id_employee_id"), table_name="project_members"
    )
    op.drop_table("project_members")
    op.drop_index(
        op.f("ix_projects_search_text"),
        table_name="projects",
        postgresql_using="gin",
        postgresql_ops={"search_text": "gin_trgm_ops"},
    )
    op.drop_index(op.f("ix_projects_organization_id_status_due_on"), table_name="projects")
    op.drop_index(op.f("ix_projects_organization_id_manager_user_id_status"), table_name="projects")
    op.drop_index(op.f("ix_projects_organization_id_department_id"), table_name="projects")
    op.drop_index(op.f("ix_projects_organization_id_customer_id"), table_name="projects")
    op.drop_index(op.f("ix_projects_organization_id_category_id"), table_name="projects")
    op.drop_index(op.f("ix_projects_organization_id_branch_id"), table_name="projects")
    op.drop_table("projects")
    op.drop_table("project_categories")
    # ### end Alembic commands ###
