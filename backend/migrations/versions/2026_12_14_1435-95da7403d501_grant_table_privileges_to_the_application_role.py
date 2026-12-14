"""Grant table privileges to the application role (D-045).

Tables and sequences that the owner role creates from now on are readable and writable by the
application role. The application role never gets DDL rights. Tables that must stay append-only,
such as audit_events (P1-13), revoke UPDATE and DELETE in their own migration.

Revision ID: 95da7403d501
Revises:
Create Date: 2026-12-14 14:35:04.180443+00:00
"""

import re
from collections.abc import Sequence

from alembic import context, op

revision: str = "95da7403d501"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ROLE_NAME = re.compile(r"[a-z_][a-z0-9_]{0,62}")


def _app_role() -> str:
    role = str(context.config.attributes["app_role"])
    if not _ROLE_NAME.fullmatch(role):
        msg = f"Application role name {role!r} must be a lowercase SQL identifier"
        raise ValueError(msg)
    return role


def upgrade() -> None:
    role = _app_role()
    op.execute(f'GRANT USAGE ON SCHEMA public TO "{role}"')
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO "{role}"'
    )
    op.execute(
        f'ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO "{role}"'
    )


def downgrade() -> None:
    role = _app_role()
    op.execute(
        f'ALTER DEFAULT PRIVILEGES IN SCHEMA public REVOKE USAGE, SELECT ON SEQUENCES FROM "{role}"'
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA public "
        f'REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM "{role}"'
    )
    op.execute(f'REVOKE USAGE ON SCHEMA public FROM "{role}"')
