"""Add the approval engine: workflows, versions, steps, instances, tasks, actions, and delegations
(P2-03, D-089).

Seeds the module's five permissions with their template grants (PERMISSIONS §5.1). The data is a
snapshot: it never imports application code.

Revision ID: ae26094b66ff
Revises: 973ffce7d0f7
Create Date: 2026-12-15 08:45:16.472598+00:00
"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "ae26094b66ff"
down_revision: str | Sequence[str] | None = "973ffce7d0f7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

ORG = "organization"
# code: (resource, action, scoped, English, Arabic, {template: data scope}).
_PERMISSIONS = {
    "approvals.tasks.act": (
        "tasks",
        "act",
        False,
        "Act on approval tasks assigned or delegated to you, and delegate your own tasks",
        "اتخاذ الإجراءات على مهام الاعتماد المسندة أو المفوَّضة إليك، وتفويض مهامك",
        {"super_admin": "all", "employee": ORG},
    ),
    "approvals.requests.view": (
        "requests",
        "view",
        True,
        "View approval requests and their history, within the grant's scope",
        "عرض طلبات الاعتماد وسجلها، ضمن نطاق الصلاحية",
        {
            "super_admin": "all",
            "ceo": "all",
            "general_manager": ORG,
            "department_manager": "department",
            "auditor": "all",
        },
    ),
    "approvals.workflows.view": (
        "workflows",
        "view",
        False,
        "View approval workflows, with their versions and steps",
        "عرض مسارات الاعتماد مع إصداراتها وخطواتها",
        {
            "super_admin": "all",
            "ceo": "all",
            "general_manager": ORG,
            "hr_manager": ORG,
            "finance_manager": ORG,
            "auditor": "all",
        },
    ),
    "approvals.workflows.manage": (
        "workflows",
        "manage",
        False,
        "Create and change approval workflows, publish their versions, and assign tasks nobody"
        " could be given",
        "إنشاء مسارات الاعتماد وتعديلها ونشر إصداراتها، وإسناد المهام التي لم يُعثر لها على معتمِد",
        {"super_admin": "all"},
    ),
    "approvals.delegations.manage": (
        "delegations",
        "manage",
        False,
        "Manage other users' approval delegations",
        "إدارة تفويضات الاعتماد الخاصة بالمستخدمين الآخرين",
        {"super_admin": "all", "hr_manager": ORG},
    ),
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
    permissions = []
    grants = []
    for code, (resource, action, scoped, english, arabic, held_by) in _PERMISSIONS.items():
        permission_id = uuid.uuid7()
        permissions.append(
            {
                "id": permission_id,
                "code": code,
                "module_id": "approvals",
                "resource": resource,
                "action": action,
                "description_en": english,
                "description_ar": arabic,
                "is_sensitive": False,
                "scope_applicable": scoped,
            }
        )
        grants += [
            {"role_id": roles[role], "permission_id": permission_id, "data_scope": scope}
            for role, scope in held_by.items()
        ]
    op.bulk_insert(_permissions, permissions)
    op.bulk_insert(_role_permissions, grants)


def upgrade() -> None:
    op.create_table(
        "approval_delegations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("delegator_user_id", sa.Uuid(), nullable=False),
        sa.Column("delegate_user_id", sa.Uuid(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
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
            "delegator_user_id <> delegate_user_id", name=op.f("ck_approval_delegations_not_self")
        ),
        sa.CheckConstraint(
            "ends_at > starts_at", name=op.f("ck_approval_delegations_ends_after_start")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_approval_delegations_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["delegate_user_id"],
            ["users.id"],
            name=op.f("fk_approval_delegations_delegate_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["delegator_user_id"],
            ["users.id"],
            name=op.f("fk_approval_delegations_delegator_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_approval_delegations_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_approval_delegations_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_approval_delegations")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_approval_delegations_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_approval_delegations_organization_id_delegate_user_id"),
        "approval_delegations",
        ["organization_id", "delegate_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_approval_delegations_organization_id_delegator_user_id"),
        "approval_delegations",
        ["organization_id", "delegator_user_id"],
        unique=False,
    )
    op.create_table(
        "workflow_definitions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=60), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("entity_type", sa.String(length=100), nullable=False),
        sa.Column("active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column(
            "cancellable_in_review", sa.Boolean(), server_default=sa.text("false"), nullable=False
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
            "code ~ '^[a-z][a-z0-9_]{1,59}$'", name=op.f("ck_workflow_definitions_code_format")
        ),
        sa.CheckConstraint(
            "entity_type ~ '^[a-z][a-z0-9_]*\\.[a-z][a-z0-9_]*$'",
            name=op.f("ck_workflow_definitions_entity_type_format"),
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_workflow_definitions_name_present"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"],
            ["users.id"],
            name=op.f("fk_workflow_definitions_created_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_workflow_definitions_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["users.id"],
            name=op.f("fk_workflow_definitions_updated_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_definitions")),
        sa.UniqueConstraint(
            "organization_id", "code", name=op.f("uq_workflow_definitions_organization_id_code")
        ),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_workflow_definitions_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_workflow_definitions_organization_id_entity_type"),
        "workflow_definitions",
        ["organization_id", "entity_type"],
        unique=False,
    )
    op.create_table(
        "workflow_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_definition_id", sa.Uuid(), nullable=False),
        sa.Column("version_no", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_by_id", sa.Uuid(), nullable=True),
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
            "(status = 'draft') = (published_at IS NULL)",
            name=op.f("ck_workflow_versions_published_at_matches"),
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'published', 'retired')", name=op.f("ck_workflow_versions_status")
        ),
        sa.CheckConstraint(
            "version_no >= 1", name=op.f("ck_workflow_versions_version_no_positive")
        ),
        sa.ForeignKeyConstraint(
            ["created_by_id"], ["users.id"], name=op.f("fk_workflow_versions_created_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_definition_id"],
            ["workflow_definitions.organization_id", "workflow_definitions.id"],
            name=op.f(
                "fk_workflow_versions_organization_id_workflow_definition_id_workflow_definitions"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_workflow_versions_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["published_by_id"],
            ["users.id"],
            name=op.f("fk_workflow_versions_published_by_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_id"], ["users.id"], name=op.f("fk_workflow_versions_updated_by_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_versions")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_workflow_versions_organization_id_id")
        ),
        sa.UniqueConstraint(
            "workflow_definition_id",
            "version_no",
            name=op.f("uq_workflow_versions_workflow_definition_id_version_no"),
        ),
    )
    op.create_index(
        op.f("ix_workflow_versions_organization_id_workflow_definition_id"),
        "workflow_versions",
        ["organization_id", "workflow_definition_id"],
        unique=False,
    )
    op.create_index(
        "uq_workflow_versions_draft",
        "workflow_versions",
        ["workflow_definition_id"],
        unique=True,
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.create_index(
        "uq_workflow_versions_published",
        "workflow_versions",
        ["workflow_definition_id"],
        unique=True,
        postgresql_where=sa.text("status = 'published'"),
    )
    op.create_table(
        "workflow_instances",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_version_id", sa.Uuid(), nullable=False),
        sa.Column("entity_type", sa.String(length=100), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("reference", sa.String(length=64), nullable=False),
        sa.Column("requester_user_id", sa.Uuid(), nullable=False),
        sa.Column("prepared_by_user_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("current_step_order", sa.SmallInteger(), nullable=True),
        sa.Column("amount", sa.Numeric(precision=19, scale=4), nullable=True),
        sa.Column("currency_code", sa.CHAR(length=3), nullable=True),
        sa.Column(
            "facts", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column(
            "submitted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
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
            "(NOT (status IN ('in_review', 'returned'))) = (completed_at IS NOT NULL)",
            name=op.f("ck_workflow_instances_completed_at_matches"),
        ),
        sa.CheckConstraint(
            "status = 'in_review' OR current_step_order IS NULL",
            name=op.f("ck_workflow_instances_step_only_in_review"),
        ),
        sa.CheckConstraint(
            "status IN ('in_review', 'approved', 'rejected', 'returned', 'cancelled')",
            name=op.f("ck_workflow_instances_status"),
        ),
        sa.CheckConstraint(
            "(amount IS NULL) = (currency_code IS NULL)",
            name=op.f("ck_workflow_instances_amount_has_currency"),
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["currencies.code"],
            name=op.f("fk_workflow_instances_currency_code_currencies"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_version_id"],
            ["workflow_versions.organization_id", "workflow_versions.id"],
            name=op.f(
                "fk_workflow_instances_organization_id_workflow_version_id_workflow_versions"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_workflow_instances_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["prepared_by_user_id"],
            ["users.id"],
            name=op.f("fk_workflow_instances_prepared_by_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["requester_user_id"],
            ["users.id"],
            name=op.f("fk_workflow_instances_requester_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_instances")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_workflow_instances_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_workflow_instances_organization_id_entity_type_entity_id"),
        "workflow_instances",
        ["organization_id", "entity_type", "entity_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_workflow_instances_organization_id_requester_user_id"),
        "workflow_instances",
        ["organization_id", "requester_user_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_workflow_instances_organization_id_workflow_version_id"),
        "workflow_instances",
        ["organization_id", "workflow_version_id"],
        unique=False,
    )
    op.create_index(
        "uq_workflow_instances_active",
        "workflow_instances",
        ["entity_type", "entity_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('in_review', 'returned')"),
    )
    op.create_table(
        "workflow_steps",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_version_id", sa.Uuid(), nullable=False),
        sa.Column("step_order", sa.SmallInteger(), nullable=False),
        sa.Column("parallel_mode", sa.String(length=10), nullable=False),
        sa.Column("name_en", sa.String(length=200), nullable=True),
        sa.Column("name_ar", sa.String(length=200), nullable=True),
        sa.Column("resolver_type", sa.String(length=100), nullable=False),
        sa.Column(
            "resolver_config",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("condition", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("sla_hours", sa.Integer(), nullable=True),
        sa.Column("escalation_action", sa.String(length=30), nullable=False),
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
            "escalation_action = 'none' OR sla_hours IS NOT NULL",
            name=op.f("ck_workflow_steps_escalation_needs_sla"),
        ),
        sa.CheckConstraint(
            "escalation_action IN ('none', 'notify', 'reassign_to_manager')",
            name=op.f("ck_workflow_steps_escalation_action"),
        ),
        sa.CheckConstraint(
            "parallel_mode IN ('all', 'any')", name=op.f("ck_workflow_steps_parallel_mode")
        ),
        sa.CheckConstraint(
            "name_en IS NOT NULL OR name_ar IS NOT NULL",
            name=op.f("ck_workflow_steps_name_present"),
        ),
        sa.CheckConstraint(
            "sla_hours BETWEEN 1 AND 2160", name=op.f("ck_workflow_steps_sla_hours_range")
        ),
        sa.CheckConstraint(
            "step_order BETWEEN 1 AND 30", name=op.f("ck_workflow_steps_step_order_range")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_version_id"],
            ["workflow_versions.organization_id", "workflow_versions.id"],
            name=op.f("fk_workflow_steps_organization_id_workflow_version_id_workflow_versions"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_workflow_steps_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_steps")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_workflow_steps_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_workflow_steps_organization_id_workflow_version_id_step_order"),
        "workflow_steps",
        ["organization_id", "workflow_version_id", "step_order"],
        unique=False,
    )
    op.create_table(
        "workflow_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_instance_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_step_id", sa.Uuid(), nullable=False),
        sa.Column("assignee_user_id", sa.Uuid(), nullable=True),
        sa.Column("delegated_from_user_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("escalated_at", sa.DateTime(timezone=True), nullable=True),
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
            "(status = 'pending') = (acted_at IS NULL)",
            name=op.f("ck_workflow_tasks_acted_at_matches"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'returned', 'skipped', 'cancelled')",
            name=op.f("ck_workflow_tasks_status"),
        ),
        sa.ForeignKeyConstraint(
            ["assignee_user_id"],
            ["users.id"],
            name=op.f("fk_workflow_tasks_assignee_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["delegated_from_user_id"],
            ["users.id"],
            name=op.f("fk_workflow_tasks_delegated_from_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_instance_id"],
            ["workflow_instances.organization_id", "workflow_instances.id"],
            name=op.f("fk_workflow_tasks_organization_id_workflow_instance_id_workflow_instances"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_step_id"],
            ["workflow_steps.organization_id", "workflow_steps.id"],
            name=op.f("fk_workflow_tasks_organization_id_workflow_step_id_workflow_steps"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_workflow_tasks_organization_id_organizations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_tasks")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_workflow_tasks_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_workflow_tasks_assignee_user_id_status"),
        "workflow_tasks",
        ["assignee_user_id", "status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_workflow_tasks_organization_id_workflow_instance_id"),
        "workflow_tasks",
        ["organization_id", "workflow_instance_id"],
        unique=False,
    )
    op.create_index(
        "ix_workflow_tasks_overdue",
        "workflow_tasks",
        ["due_at"],
        unique=False,
        postgresql_where=sa.text("status = 'pending' AND escalated_at IS NULL"),
    )
    op.create_table(
        "workflow_actions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_instance_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_task_id", sa.Uuid(), nullable=True),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("on_behalf_of_user_id", sa.Uuid(), nullable=True),
        sa.Column("target_user_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column(
            "occurred_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "action IN ('submit', 'resubmit', 'approve', 'reject', 'return', 'cancel', 'delegate',"
            " 'reassign', 'escalate', 'comment')",
            name=op.f("ck_workflow_actions_action"),
        ),
        sa.CheckConstraint(
            "char_length(comment) <= 2000", name=op.f("ck_workflow_actions_comment_length")
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"], ["users.id"], name=op.f("fk_workflow_actions_actor_user_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["on_behalf_of_user_id"],
            ["users.id"],
            name=op.f("fk_workflow_actions_on_behalf_of_user_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_instance_id"],
            ["workflow_instances.organization_id", "workflow_instances.id"],
            name=op.f(
                "fk_workflow_actions_organization_id_workflow_instance_id_workflow_instances"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_task_id"],
            ["workflow_tasks.organization_id", "workflow_tasks.id"],
            name=op.f("fk_workflow_actions_organization_id_workflow_task_id_workflow_tasks"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_workflow_actions_organization_id_organizations"),
        ),
        sa.ForeignKeyConstraint(
            ["target_user_id"], ["users.id"], name=op.f("fk_workflow_actions_target_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workflow_actions")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_workflow_actions_organization_id_id")
        ),
    )
    op.create_index(
        op.f("ix_workflow_actions_organization_id_workflow_instance_id_occurred_at"),
        "workflow_actions",
        ["organization_id", "workflow_instance_id", "occurred_at"],
        unique=False,
    )
    _seed()


def downgrade() -> None:
    for statement in (
        "DELETE FROM role_permissions WHERE permission_id IN"
        " (SELECT id FROM permissions WHERE module_id = 'approvals')",
        "DELETE FROM permissions WHERE module_id = 'approvals'",
    ):
        op.execute(statement)
    op.drop_index(
        op.f("ix_workflow_actions_organization_id_workflow_instance_id_occurred_at"),
        table_name="workflow_actions",
    )
    op.drop_table("workflow_actions")
    op.drop_index(
        "ix_workflow_tasks_overdue",
        table_name="workflow_tasks",
        postgresql_where=sa.text("status = 'pending' AND escalated_at IS NULL"),
    )
    op.drop_index(
        op.f("ix_workflow_tasks_organization_id_workflow_instance_id"), table_name="workflow_tasks"
    )
    op.drop_index(op.f("ix_workflow_tasks_assignee_user_id_status"), table_name="workflow_tasks")
    op.drop_table("workflow_tasks")
    op.drop_index(
        op.f("ix_workflow_steps_organization_id_workflow_version_id_step_order"),
        table_name="workflow_steps",
    )
    op.drop_table("workflow_steps")
    op.drop_index(
        "uq_workflow_instances_active",
        table_name="workflow_instances",
        postgresql_where=sa.text("status IN ('in_review', 'returned')"),
    )
    op.drop_index(
        op.f("ix_workflow_instances_organization_id_workflow_version_id"),
        table_name="workflow_instances",
    )
    op.drop_index(
        op.f("ix_workflow_instances_organization_id_requester_user_id"),
        table_name="workflow_instances",
    )
    op.drop_index(
        op.f("ix_workflow_instances_organization_id_entity_type_entity_id"),
        table_name="workflow_instances",
    )
    op.drop_table("workflow_instances")
    op.drop_index(
        "uq_workflow_versions_published",
        table_name="workflow_versions",
        postgresql_where=sa.text("status = 'published'"),
    )
    op.drop_index(
        "uq_workflow_versions_draft",
        table_name="workflow_versions",
        postgresql_where=sa.text("status = 'draft'"),
    )
    op.drop_index(
        op.f("ix_workflow_versions_organization_id_workflow_definition_id"),
        table_name="workflow_versions",
    )
    op.drop_table("workflow_versions")
    op.drop_index(
        op.f("ix_workflow_definitions_organization_id_entity_type"),
        table_name="workflow_definitions",
    )
    op.drop_table("workflow_definitions")
    op.drop_index(
        op.f("ix_approval_delegations_organization_id_delegator_user_id"),
        table_name="approval_delegations",
    )
    op.drop_index(
        op.f("ix_approval_delegations_organization_id_delegate_user_id"),
        table_name="approval_delegations",
    )
    op.drop_table("approval_delegations")
