"""add the audit trail and security events, append-only, with the audit permissions

- `audit_events` and `login_events` refuse updates, deletes, and truncation, by trigger and by
  privilege: the application role may only insert and read them (SECURITY §13).
- `security_events` refuses deletes, and updates of anything but `alerted_at`.
- Seeds the three audit permissions and the templates' grants (PERMISSIONS §5.1). The data is a
  snapshot: it never imports application code.

Revision ID: bdc562fc2c38
Revises: 43ac4b1313a4
Create Date: 2026-12-14 22:59:08.857942+00:00
"""

import re
import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import context, op
from sqlalchemy.dialects import postgresql

revision: str = "bdc562fc2c38"
down_revision: str | Sequence[str] | None = "43ac4b1313a4"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ROLE_NAME = re.compile(r"[a-z_][a-z0-9_]{0,62}")

# (code, sensitive, description in English, description in Arabic)
_PERMISSIONS = (
    ('audit.view', True, 'View the audit trail: who changed what, when, and from where', 'عرض سجل التدقيق: من غيّر ماذا ومتى ومن أين'),
    ('audit.security_events.view', False, 'View security events: lockouts, token reuse, password, two-step verification, and role changes', 'عرض الأحداث الأمنية: قفل الحسابات وإعادة استخدام الرموز وتغييرات كلمات المرور والتحقق بخطوتين والأدوار'),
    ('audit.login_history.view', False, 'View the sign-in history of the organization\'s members', 'عرض سجل تسجيل الدخول لأعضاء الجهة'),
)  # fmt: skip

_VIEW, _SECURITY, _LOGINS = (code for code, *_ in _PERMISSIONS)
_ALL_AUDIT = {_VIEW: "all", _SECURITY: "all", _LOGINS: "all"}
_GRANTS = {
    "super_admin": _ALL_AUDIT,
    "auditor": _ALL_AUDIT,
    "ceo": {_VIEW: "all"},
    "general_manager": {_VIEW: "organization"},
    "hr_manager": {_VIEW: "organization"},
    "finance_manager": {_VIEW: "organization"},
    "it_admin": {_SECURITY: "organization", _LOGINS: "organization"},
}

_REFUSE_CHANGE = """
CREATE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = 'insufficient_privilege';
END
$$
"""
_ALERTED_AT_ONLY = """
CREATE FUNCTION security_events_alerted_at_only() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF to_jsonb(NEW) - 'alerted_at' IS DISTINCT FROM to_jsonb(OLD) - 'alerted_at' THEN
        RAISE EXCEPTION 'only alerted_at of a security event can change'
            USING ERRCODE = 'insufficient_privilege';
    END IF;
    RETURN NEW;
END
$$
"""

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


def _app_role() -> str:
    role = str(context.config.attributes["app_role"])
    if not _ROLE_NAME.fullmatch(role):
        msg = f"Application role name {role!r} must be a lowercase SQL identifier"
        raise ValueError(msg)
    return role


def _append_only(table: str) -> None:
    op.execute(
        f"CREATE TRIGGER {table}_append_only BEFORE UPDATE OR DELETE ON {table} "
        "FOR EACH ROW EXECUTE FUNCTION refuse_change()"
    )
    op.execute(
        f"CREATE TRIGGER {table}_no_truncate BEFORE TRUNCATE ON {table} "
        "FOR EACH STATEMENT EXECUTE FUNCTION refuse_change()"
    )


def _protect(role: str) -> None:
    op.execute(_REFUSE_CHANGE)
    op.execute(_ALERTED_AT_ONLY)
    for table in ("audit_events", "login_events"):
        _append_only(table)
        op.execute(f'REVOKE UPDATE, DELETE, TRUNCATE ON {table} FROM "{role}"')
    op.execute(
        "CREATE TRIGGER security_events_alerted_at_only BEFORE UPDATE ON security_events "
        "FOR EACH ROW EXECUTE FUNCTION security_events_alerted_at_only()"
    )
    op.execute(
        "CREATE TRIGGER security_events_no_delete BEFORE DELETE ON security_events "
        "FOR EACH ROW EXECUTE FUNCTION refuse_change()"
    )
    op.execute(
        "CREATE TRIGGER security_events_no_truncate BEFORE TRUNCATE ON security_events "
        "FOR EACH STATEMENT EXECUTE FUNCTION refuse_change()"
    )
    op.execute(f'REVOKE UPDATE, DELETE, TRUNCATE ON security_events FROM "{role}"')
    op.execute(f'GRANT UPDATE (alerted_at) ON security_events TO "{role}"')
    op.execute(f'REVOKE DELETE, TRUNCATE ON audit_chain_heads FROM "{role}"')


def _seed() -> None:
    ids = {code: uuid.uuid7() for code, *_ in _PERMISSIONS}
    rows = []
    for code, sensitive, description_en, description_ar in _PERMISSIONS:
        module_id, *middle, action = code.split(".")
        rows.append(
            {
                "id": ids[code],
                "code": code,
                "module_id": module_id,
                "resource": middle[0] if middle else None,
                "action": action,
                "description_en": description_en,
                "description_ar": description_ar,
                "is_sensitive": sensitive,
                "scope_applicable": True,
            }
        )
    op.bulk_insert(_permissions, rows)
    templates = sa.text("SELECT code, id FROM roles WHERE organization_id IS NULL")
    roles: dict[str, uuid.UUID] = {code: id_ for code, id_ in op.get_bind().execute(templates)}
    grants = [
        {"role_id": roles[role], "permission_id": ids[code], "data_scope": scope}
        for role, granted in _GRANTS.items()
        for code, scope in granted.items()
    ]
    op.bulk_insert(_role_permissions, grants)


def upgrade() -> None:
    # ### commands auto generated by Alembic - please adjust! ###
    op.create_table(
        "audit_chain_heads",
        sa.Column("chain_id", sa.Uuid(), nullable=False),
        sa.Column("last_seq", sa.BigInteger(), nullable=False),
        sa.Column("last_hash", sa.LargeBinary(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "last_seq >= 0", name=op.f("ck_audit_chain_heads_last_seq_not_negative")
        ),
        sa.CheckConstraint(
            "octet_length(last_hash) = 32", name=op.f("ck_audit_chain_heads_last_hash_sha256")
        ),
        sa.PrimaryKeyConstraint("chain_id", name=op.f("pk_audit_chain_heads")),
    )
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("chain_id", sa.Uuid(), nullable=False),
        sa.Column("chain_seq", sa.BigInteger(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("actor_type", sa.String(length=20), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=100), nullable=True),
        sa.Column("entity_id", sa.Uuid(), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("ip_address", postgresql.INET(), nullable=True),
        sa.Column("user_agent", sa.String(length=300), nullable=True),
        sa.Column("changes", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("prev_hash", sa.LargeBinary(), nullable=False),
        sa.Column("hash", sa.LargeBinary(), nullable=False),
        sa.CheckConstraint(
            "action ~ '^[a-z][a-z0-9_]*(\\.[a-z][a-z0-9_]*)+$'",
            name=op.f("ck_audit_events_action_format"),
        ),
        sa.CheckConstraint(
            "actor_type IN ('user', 'anonymous', 'system')", name=op.f("ck_audit_events_actor_type")
        ),
        sa.CheckConstraint("chain_seq > 0", name=op.f("ck_audit_events_chain_seq_positive")),
        sa.CheckConstraint("octet_length(hash) = 32", name=op.f("ck_audit_events_hash_sha256")),
        sa.CheckConstraint(
            "octet_length(prev_hash) = 32", name=op.f("ck_audit_events_prev_hash_sha256")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_events")),
        sa.UniqueConstraint(
            "chain_id", "chain_seq", name=op.f("uq_audit_events_chain_id_chain_seq")
        ),
    )
    op.create_index(
        op.f("ix_audit_events_actor_user_id_occurred_at"),
        "audit_events",
        ["actor_user_id", "occurred_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_events_entity_type_entity_id_occurred_at"),
        "audit_events",
        ["entity_type", "entity_id", "occurred_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_audit_events_organization_id_occurred_at"),
        "audit_events",
        ["organization_id", "occurred_at"],
        unique=False,
    )
    op.create_table(
        "security_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=True),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("event_type", sa.String(length=50), nullable=False),
        sa.Column("severity", sa.String(length=10), nullable=False),
        sa.Column("ip_address", postgresql.INET(), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("audit_event_id", sa.Uuid(), nullable=False),
        sa.Column("alerted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "event_type IN ('token_reuse', 'account_locked', 'account_unlocked', 'account_suspended', 'account_reactivated', 'sessions_revoked', 'password_changed', 'password_reset', 'mfa_enabled', 'mfa_disabled', 'mfa_reset', 'mfa_recovery_codes_regenerated', 'mfa_recovery_code_used', 'role_changed', 'role_assigned', 'role_revoked', 'hash_chain_break')",
            name=op.f("ck_security_events_event_type"),
        ),
        sa.CheckConstraint(
            "severity IN ('info', 'warning', 'high', 'critical')",
            name=op.f("ck_security_events_severity"),
        ),
        sa.ForeignKeyConstraint(
            ["audit_event_id"],
            ["audit_events.id"],
            name=op.f("fk_security_events_audit_event_id_audit_events"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_security_events")),
    )
    op.create_index(
        op.f("ix_security_events_audit_event_id"),
        "security_events",
        ["audit_event_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_security_events_organization_id_occurred_at"),
        "security_events",
        ["organization_id", "occurred_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_security_events_user_id_occurred_at"),
        "security_events",
        ["user_id", "occurred_at"],
        unique=False,
    )
    # ### end Alembic commands ###
    _protect(_app_role())
    _seed()


def downgrade() -> None:
    role = _app_role()
    codes = sa.text("SELECT id FROM permissions WHERE code LIKE 'audit.%'")
    op.execute(f"DELETE FROM role_permissions WHERE permission_id IN ({codes.text})")
    op.execute(f"DELETE FROM permissions WHERE id IN ({codes.text})")
    op.execute("DROP TRIGGER login_events_append_only ON login_events")
    op.execute("DROP TRIGGER login_events_no_truncate ON login_events")
    op.execute(f'GRANT UPDATE, DELETE ON login_events TO "{role}"')
    # ### commands auto generated by Alembic - please adjust! ###
    op.drop_index(op.f("ix_security_events_user_id_occurred_at"), table_name="security_events")
    op.drop_index(
        op.f("ix_security_events_organization_id_occurred_at"), table_name="security_events"
    )
    op.drop_index(op.f("ix_security_events_audit_event_id"), table_name="security_events")
    op.drop_table("security_events")
    op.drop_index(op.f("ix_audit_events_organization_id_occurred_at"), table_name="audit_events")
    op.drop_index(
        op.f("ix_audit_events_entity_type_entity_id_occurred_at"), table_name="audit_events"
    )
    op.drop_index(op.f("ix_audit_events_actor_user_id_occurred_at"), table_name="audit_events")
    op.drop_table("audit_events")
    op.drop_table("audit_chain_heads")
    # ### end Alembic commands ###
    op.execute("DROP FUNCTION security_events_alerted_at_only()")
    op.execute("DROP FUNCTION refuse_change()")
