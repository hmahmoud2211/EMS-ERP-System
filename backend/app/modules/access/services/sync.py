"""Permission sync: the `permissions` table follows the code registry (DATABASE_SCHEMA §5).

- A registered code missing from the table is added. A row whose flags or descriptions changed is
  refreshed, and a deprecated one that is registered again is restored.
- A row whose code is no longer registered is marked deprecated, never deleted, so the roles that
  granted it keep their history. Deprecated permissions grant nothing.
- The system role (`super_admin`) is given every current permission at `all` scope.

Codes are never invented in the database. Migrations seed the catalogue for the templates; a
deployment runs the sync after migrating (P1-15).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import literal, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import translate
from app.core.permissions import PermissionDefinition
from app.modules.access.models import Permission, Role, RolePermission
from app.modules.access.repositories.catalogue import PermissionRepository
from app.shared.services.scope import DataScope


@dataclass(frozen=True)
class SyncReport:
    added: tuple[str, ...]
    refreshed: tuple[str, ...]
    deprecated: tuple[str, ...]


def catalogue_values(definition: PermissionDefinition) -> dict[str, Any]:
    """The row a definition stands for. Descriptions come from `permissions.<code>` messages."""
    module_id, *middle, action = definition.code.split(".")
    key = f"permissions.{definition.code}"
    return {
        "code": definition.code,
        "module_id": module_id,
        "resource": middle[0] if middle else None,
        "action": action,
        "description_en": translate(key, "en"),
        "description_ar": translate(key, "ar"),
        "is_sensitive": definition.sensitive,
        "scope_applicable": definition.scoped,
    }


async def sync_permissions(
    session: AsyncSession, definitions: Mapping[str, PermissionDefinition]
) -> SyncReport:
    """Brings the catalogue in line with `definitions` and commits."""
    rows = {row.code: row for row in await PermissionRepository(session).everything()}
    added: list[str] = []
    refreshed: list[str] = []
    for code, definition in sorted(definitions.items()):
        values = catalogue_values(definition)
        row = rows.get(code)
        if row is None:
            session.add(Permission(**values))
            added.append(code)
        elif row.deprecated_at is not None or any(
            getattr(row, name) != value for name, value in values.items()
        ):
            for name, value in values.items():
                setattr(row, name, value)
            row.deprecated_at = None
            refreshed.append(code)
    now = datetime.now(UTC)
    deprecated = sorted(
        code for code, row in rows.items() if code not in definitions and row.deprecated_at is None
    )
    for code in deprecated:
        rows[code].deprecated_at = now
    await session.flush()
    await _grant_everything_to_system_roles(session)
    await session.commit()
    return SyncReport(tuple(added), tuple(refreshed), tuple(deprecated))


async def _grant_everything_to_system_roles(session: AsyncSession) -> None:
    missing = (
        select(Role.id, Permission.id, literal(DataScope.ALL.value))
        .join(Permission, Permission.deprecated_at.is_(None))
        .where(Role.is_system)
    )
    statement = (
        insert(RolePermission)
        .from_select(["role_id", "permission_id", "data_scope"], missing)
        .on_conflict_do_nothing()
    )
    await session.execute(statement)
