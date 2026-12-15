"""Add cost centers, and each department's usual one (P2-09, D-095).

Seeds `organizations.cost_centers.manage` with its template grants: the finance manager keeps the
cost centers, though `organizations` owns them (PERMISSIONS §6.5).

Revision ID: cd11181f30e2
Revises: 6f0c2d7be914
Create Date: 2026-12-15 15:22:20.822653+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "cd11181f30e2"
down_revision: str | Sequence[str] | None = "6f0c2d7be914"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_PERMISSION = "organizations.cost_centers.manage"
_GRANTS = {"super_admin": "all", "finance_manager": "organization"}
# `organizations.view` now shows cost centers too: (the new texts, the ones before).
_VIEW = (
    (
        "View the organization structure: companies, branches, departments, teams, positions,"
        " cost centers",
        "عرض الهيكل التنظيمي: الشركات والفروع والإدارات والفرق والمسميات الوظيفية ومراكز التكلفة",
    ),
    (
        "View the organization structure: companies, branches, departments, teams, positions",
        "عرض الهيكل التنظيمي: الشركات والفروع والإدارات والفرق والمسميات الوظيفية",
    ),
)


def _describe_view(texts: tuple[str, str]) -> None:
    op.get_bind().execute(
        sa.text(
            "UPDATE permissions SET description_en = :english, description_ar = :arabic"
            " WHERE code = 'organizations.view'"
        ),
        {"english": texts[0], "arabic": texts[1]},
    )


def _seed() -> None:
    bind = op.get_bind()
    permission_id = uuid.uuid7()
    bind.execute(
        sa.text(
            "INSERT INTO permissions (id, code, module_id, resource, action, description_en,"
            " description_ar, is_sensitive, scope_applicable) VALUES (:id, :code, 'organizations',"
            " 'cost_centers', 'manage', :english, :arabic, false, true)"
        ),
        {
            "id": permission_id,
            "code": _PERMISSION,
            "english": "Create, update, move, and deactivate cost centers",
            "arabic": "إنشاء مراكز التكلفة وتعديلها ونقلها وإلغاء تفعيلها",
        },
    )
    templates = sa.text("SELECT code, id FROM roles WHERE organization_id IS NULL")
    roles = {row.code: row.id for row in bind.execute(templates)}
    grant = sa.text(
        "INSERT INTO role_permissions (role_id, permission_id, data_scope)"
        " VALUES (:role_id, :permission_id, :scope)"
    )
    for template, scope in _GRANTS.items():
        values = {"role_id": roles[template], "permission_id": permission_id, "scope": scope}
        bind.execute(grant, values)


def upgrade() -> None:
    op.create_table(
        "cost_centers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("parent_id", sa.Uuid(), nullable=True),
        sa.Column("path", sa.Text(), nullable=False),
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
        sa.CheckConstraint("status IN ('active', 'inactive')", name=op.f("ck_cost_centers_status")),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL", name=op.f("ck_cost_centers_name_present")
        ),
        sa.CheckConstraint("parent_id <> id", name=op.f("ck_cost_centers_not_own_parent")),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_cost_centers_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "parent_id"],
            ["cost_centers.organization_id", "cost_centers.id"],
            name=op.f("fk_cost_centers_organization_id_parent_id_cost_centers"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_cost_centers_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_cost_centers_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cost_centers")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_cost_centers_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_cost_centers_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_cost_centers_organization_id_parent_id"),
        "cost_centers",
        ["organization_id", "parent_id"],
        unique=False,
    )
    op.create_index(
        "ix_cost_centers_path",
        "cost_centers",
        ["path"],
        unique=False,
        postgresql_ops={"path": "text_pattern_ops"},
    )
    op.add_column("departments", sa.Column("cost_center_id", sa.Uuid(), nullable=True))
    op.create_index(
        op.f("ix_departments_organization_id_cost_center_id"),
        "departments",
        ["organization_id", "cost_center_id"],
        unique=False,
    )
    op.create_foreign_key(
        op.f("fk_departments_organization_id_cost_center_id_cost_centers"),
        "departments",
        "cost_centers",
        ["organization_id", "cost_center_id"],
        ["organization_id", "id"],
    )
    _seed()
    _describe_view(_VIEW[0])


def downgrade() -> None:
    _describe_view(_VIEW[1])
    bind = op.get_bind()
    codes = {"code": _PERMISSION}
    bind.execute(
        sa.text(
            "DELETE FROM role_permissions WHERE permission_id IN"
            " (SELECT id FROM permissions WHERE code = :code)"
        ),
        codes,
    )
    bind.execute(sa.text("DELETE FROM permissions WHERE code = :code"), codes)
    op.drop_constraint(
        op.f("fk_departments_organization_id_cost_center_id_cost_centers"),
        "departments",
        type_="foreignkey",
    )
    op.drop_index(op.f("ix_departments_organization_id_cost_center_id"), table_name="departments")
    op.drop_column("departments", "cost_center_id")
    op.drop_index(
        "ix_cost_centers_path",
        table_name="cost_centers",
        postgresql_ops={"path": "text_pattern_ops"},
    )
    op.drop_index(op.f("ix_cost_centers_organization_id_parent_id"), table_name="cost_centers")
    op.drop_table("cost_centers")
