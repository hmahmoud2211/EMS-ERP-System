"""Add documents, their versions, folders, categories, and retention policies (P2-06, D-092).

Seeds the module's permissions with their template grants (PERMISSIONS §6.1). The data is a
snapshot: it never imports application code.

Revision ID: 38991f04d1f6
Revises: b49902b0040a
Create Date: 2026-12-15 12:51:04.172702+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "38991f04d1f6"
down_revision: str | Sequence[str] | None = "b49902b0040a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# code: (English, Arabic, sensitive, whether a data scope means something).
_PERMISSIONS = {
    "documents.view": (
        "View internal documents, and the folders and categories they are in",
        "عرض المستندات الداخلية والمجلدات والفئات التي تضمها",
        False,
        True,
    ),
    "documents.create": (
        "Upload new documents, which are then yours",
        "رفع مستندات جديدة تصبح ملكًا لك",
        False,
        False,
    ),
    "documents.update": (
        "Change documents: their details, versions, owner, approval, and archiving",
        "تعديل المستندات: بياناتها وإصداراتها ومالكها واعتمادها وأرشفتها",
        False,
        True,
    ),
    "documents.delete": (
        "Delete documents for good, once nothing requires keeping them",
        "حذف المستندات نهائيًا عندما لا يوجد ما يوجب الاحتفاظ بها",
        False,
        True,
    ),
    "documents.confidential.view": (
        "View confidential documents and folders",
        "عرض المستندات والمجلدات السرية",
        True,
        True,
    ),
    "documents.restricted.view": (
        "View restricted and confidential documents and folders",
        "عرض المستندات والمجلدات المقيدة والسرية",
        True,
        True,
    ),
    "documents.folders.manage": (
        "Create, move, rename, and delete document folders, and set their confidentiality",
        "إنشاء مجلدات المستندات ونقلها وإعادة تسميتها وحذفها وتحديد درجة سريتها",
        False,
        False,
    ),
    "documents.retention.manage": (
        "Manage document categories and retention policies, and choose what a document is kept under",
        "إدارة فئات المستندات وسياسات الاحتفاظ، واختيار السياسة التي يُحفظ بموجبها المستند",
        False,
        False,
    ),
}
_VIEW, _CREATE, _UPDATE = ("documents.view", "documents.create", "documents.update")
_DELETE, _CONFIDENTIAL = ("documents.delete", "documents.confidential.view")
_RESTRICTED = "documents.restricted.view"
_WRITES = (_VIEW, _CREATE, _UPDATE)
# template: (data scope, codes). A project role reaches its own until projects exist (Phase 5).
_GRANTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "super_admin": ("all", tuple(_PERMISSIONS)),
    "ceo": ("all", (_VIEW, _CONFIDENTIAL)),
    "general_manager": ("organization", (*_WRITES, _CONFIDENTIAL)),
    "department_manager": ("department", (*_WRITES, _CONFIDENTIAL)),
    "hr_manager": ("organization", (*_WRITES, _DELETE, _CONFIDENTIAL, _RESTRICTED)),
    "hr_officer": ("organization", _WRITES),
    "finance_manager": ("organization", (*_WRITES, _CONFIDENTIAL)),
    "accountant": ("organization", _WRITES),
    "sales_manager": ("organization", _WRITES),
    "sales_engineer": ("own", _WRITES),
    "project_manager": ("own", _WRITES),
    "project_engineer": ("own", _WRITES),
    "site_engineer": ("own", (_VIEW, _CREATE)),
    "procurement_manager": ("organization", _WRITES),
    "purchasing_officer": ("organization", _WRITES),
    "warehouse_manager": ("branch", _WRITES),
    "warehouse_keeper": ("branch", (_VIEW, _CREATE)),
    "maintenance_engineer": ("own", (_VIEW, _CREATE)),
    "it_admin": ("organization", (_VIEW,)),
    "employee": ("organization", (_VIEW,)),
    "auditor": ("all", (_VIEW, _CONFIDENTIAL, _RESTRICTED)),
}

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
                "module_id": "documents",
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
            for role, (scope, codes) in _GRANTS.items()
            for code in codes
        ],
    )



def upgrade() -> None:
    op.create_table(
        "document_folders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "confidentiality", sa.String(length=12), server_default="internal", nullable=False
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
            "confidentiality IN ('internal', 'confidential', 'restricted')",
            name=op.f("ck_document_folders_confidentiality"),
        ),
        sa.CheckConstraint("parent_id <> id", name=op.f("ck_document_folders_not_its_own_parent")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_document_folders_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "parent_id"],
            ["document_folders.organization_id", "document_folders.id"],
            name=op.f("fk_document_folders_organization_id_parent_id_document_folders"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_document_folders_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_document_folders_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_folders")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_document_folders_organization_id_id")
        ),
    )
    op.create_index(
        "uq_document_folders_name",
        "document_folders",
        ["organization_id", "parent_id", sa.literal_column("lower(name)")],
        unique=True,
        postgresql_nulls_not_distinct=True,
    )
    op.create_table(
        "retention_policies",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("retain_days", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=10), nullable=False),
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
            "action IN ('review', 'archive', 'delete')", name=op.f("ck_retention_policies_action")
        ),
        sa.CheckConstraint(
            "code ~ '^[a-z][a-z0-9_]{1,59}$'", name=op.f("ck_retention_policies_code_format")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_retention_policies_name_present"),
        ),
        sa.CheckConstraint(
            "retain_days BETWEEN 1 AND 36525", name=op.f("ck_retention_policies_retain_days_range")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_retention_policies_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_retention_policies_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_retention_policies_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_retention_policies")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_retention_policies_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_retention_policies_organization_id_id")
        ),
    )
    op.create_table(
        "document_categories",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("retention_policy_id", sa.Uuid(), nullable=True),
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
            "code ~ '^[a-z][a-z0-9_]{1,59}$'", name=op.f("ck_document_categories_code_format")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_document_categories_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_document_categories_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "retention_policy_id"],
            ["retention_policies.organization_id", "retention_policies.id"],
            name=op.f(
                "fk_document_categories_organization_id_retention_policy_id_retention_policies"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_document_categories_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_document_categories_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_categories")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_document_categories_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_document_categories_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_document_categories_organization_id_retention_policy_id"),
        "document_categories",
        ["organization_id", "retention_policy_id"],
        unique=False,
    )
    op.create_table(
        "documents",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.String(length=40), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("folder_id", sa.Uuid(), nullable=True),
        sa.Column("category_id", sa.Uuid(), nullable=True),
        sa.Column("confidentiality", sa.String(length=12), nullable=False),
        sa.Column("status", sa.String(length=12), nullable=False),
        sa.Column(
            "tags", postgresql.ARRAY(sa.String(length=50)), server_default="{}", nullable=False
        ),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("current_version_no", sa.Integer(), server_default="1", nullable=False),
        sa.Column("expires_on", sa.Date(), nullable=True),
        sa.Column("remind_days_before", sa.SmallInteger(), server_default="30", nullable=False),
        sa.Column("reminded_for", sa.Date(), nullable=True),
        sa.Column("retention_policy_id", sa.Uuid(), nullable=True),
        sa.Column("retention_applied_at", sa.DateTime(timezone=True), nullable=True),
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
            "confidentiality IN ('internal', 'confidential', 'restricted')",
            name=op.f("ck_documents_confidentiality"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'in_review', 'returned', 'approved', 'rejected', 'archived')",
            name=op.f("ck_documents_status"),
        ),
        sa.CheckConstraint(
            "char_length(description) <= 2000", name=op.f("ck_documents_description_length")
        ),
        sa.CheckConstraint(
            "remind_days_before BETWEEN 0 AND 365",
            name=op.f("ck_documents_remind_days_before_range"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_documents_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "category_id"],
            ["document_categories.organization_id", "document_categories.id"],
            name=op.f("fk_documents_organization_id_category_id_document_categories"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "folder_id"],
            ["document_folders.organization_id", "document_folders.id"],
            name=op.f("fk_documents_organization_id_folder_id_document_folders"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "retention_policy_id"],
            ["retention_policies.organization_id", "retention_policies.id"],
            name=op.f("fk_documents_organization_id_retention_policy_id_retention_policies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_documents_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_user_id"], ["users.id"], name=op.f("fk_documents_owner_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_documents_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_documents")),
        sa.UniqueConstraint("organization_id", "id", name=op.f("uq_documents_organization_id_id")),
        sa.UniqueConstraint(
            "organization_id", "number", name=op.f("uq_documents_organization_id_number")
        ),
    )
    op.create_index(
        "ix_documents_expiry",
        "documents",
        ["expires_on"],
        unique=False,
        postgresql_where=sa.text("expires_on IS NOT NULL"),
    )
    op.create_index(
        op.f("ix_documents_organization_id_category_id"),
        "documents",
        ["organization_id", "category_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_documents_organization_id_folder_id"),
        "documents",
        ["organization_id", "folder_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_documents_organization_id_owner_user_id"),
        "documents",
        ["organization_id", "owner_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_documents_retention",
        "documents",
        ["retention_policy_id"],
        unique=False,
        postgresql_where=sa.text("retention_policy_id IS NOT NULL"),
    )
    op.create_index(
        "ix_documents_tags", "documents", ["tags"], unique=False, postgresql_using="gin"
    )
    op.create_table(
        "document_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("change_note", sa.String(length=500), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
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
            "version_no >= 1", name=op.f("ck_document_versions_version_no_positive")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_document_versions_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "document_id"],
            ["documents.organization_id", "documents.id"],
            name=op.f("fk_document_versions_organization_id_document_id_documents"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "file_id"],
            ["stored_files.organization_id", "stored_files.id"],
            name=op.f("fk_document_versions_organization_id_file_id_stored_files"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_document_versions_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_document_versions_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_document_versions")),
        sa.UniqueConstraint(
            "document_id", "version_no", name=op.f("uq_document_versions_document_id_version_no")
        ),
        sa.UniqueConstraint("file_id", name=op.f("uq_document_versions_file_id")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_document_versions_organization_id_id")
        ),
    )
    _seed()


def downgrade() -> None:
    for statement in (
        "DELETE FROM role_permissions WHERE permission_id IN"
        " (SELECT id FROM permissions WHERE module_id = 'documents')",
        "DELETE FROM permissions WHERE module_id = 'documents'",
    ):
        op.execute(statement)
    op.drop_table("document_versions")
    op.drop_index("ix_documents_tags", table_name="documents", postgresql_using="gin")
    op.drop_index(
        "ix_documents_retention",
        table_name="documents",
        postgresql_where=sa.text("retention_policy_id IS NOT NULL"),
    )
    op.drop_index(op.f("ix_documents_organization_id_owner_user_id"), table_name="documents")
    op.drop_index(op.f("ix_documents_organization_id_folder_id"), table_name="documents")
    op.drop_index(op.f("ix_documents_organization_id_category_id"), table_name="documents")
    op.drop_index(
        "ix_documents_expiry",
        table_name="documents",
        postgresql_where=sa.text("expires_on IS NOT NULL"),
    )
    op.drop_table("documents")
    op.drop_index(
        op.f("ix_document_categories_organization_id_retention_policy_id"),
        table_name="document_categories",
    )
    op.drop_table("document_categories")
    op.drop_table("retention_policies")
    op.drop_index(
        "uq_document_folders_name",
        table_name="document_folders",
        postgresql_nulls_not_distinct=True,
    )
    op.drop_table("document_folders")
