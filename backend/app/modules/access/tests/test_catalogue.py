"""The permission catalogue follows the code registry (PERMISSIONS §4, DATABASE_SCHEMA §5)."""

import dataclasses
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.core.permissions import PermissionDefinition
from app.main import build_registry
from app.modules.access import permissions
from app.modules.access.enums import SUPER_ADMIN
from app.modules.access.models import Permission, Role, RolePermission
from app.modules.access.services.sync import SyncReport, sync_permissions
from app.modules.access.tests.endpoints import PERMISSIONS
from app.modules.access.tests.factories import AccessRecords
from tests.support.access import GrantTable, caller_with

NOTHING = SyncReport((), (), ())
EXTRA = "access.synthetic.check"


def registered() -> dict[str, PermissionDefinition]:
    return dict(build_registry().permissions)


async def _row(session: AsyncSession, code: str) -> Permission:
    statement = select(Permission).where(Permission.code == code)
    return (await session.execute(statement.execution_options(populate_existing=True))).scalar_one()


async def _system_scope(session: AsyncSession, code: str) -> str | None:
    statement = (
        select(RolePermission.data_scope)
        .join(Role, Role.id == RolePermission.role_id)
        .join(Permission, Permission.id == RolePermission.permission_id)
        .where(Role.code == SUPER_ADMIN, Role.organization_id.is_(None), Permission.code == code)
    )
    return (await session.execute(statement)).scalar_one_or_none()


def test_every_permission_is_described_in_both_languages() -> None:
    for code in registered():
        for locale in SUPPORTED_LOCALES:
            assert has_message(f"permissions.{code}", locale), (code, locale)


async def test_the_migrated_catalogue_matches_the_registry(db_session: AsyncSession) -> None:
    """The migration's snapshot has every permission, flag, and description of the code."""
    assert await sync_permissions(db_session, registered()) == NOTHING


async def test_sync_adds_refreshes_and_deprecates(db_session: AsyncSession) -> None:
    definitions = registered()
    del definitions["employees.delete"]
    definitions["users.view"] = dataclasses.replace(definitions["users.view"], sensitive=True)
    definitions[EXTRA] = PermissionDefinition(EXTRA)

    report = await sync_permissions(db_session, definitions)

    assert report == SyncReport((EXTRA,), ("users.view",), ("employees.delete",))
    assert (await _row(db_session, "users.view")).is_sensitive
    added = await _row(db_session, EXTRA)
    assert (added.module_id, added.resource, added.action) == ("access", "synthetic", "check")
    assert (await _row(db_session, "employees.delete")).deprecated_at is not None
    # The system role gets every new permission; grants of a deprecated one stay, as history.
    assert await _system_scope(db_session, EXTRA) == "all"
    assert await _system_scope(db_session, "employees.delete") == "all"


async def test_sync_restores_what_is_registered_again_and_is_idempotent(
    db_session: AsyncSession,
) -> None:
    trimmed = registered()
    del trimmed["employees.delete"]
    await sync_permissions(db_session, trimmed)

    report = await sync_permissions(db_session, registered())

    assert report == SyncReport((), ("employees.delete",), ())
    assert (await _row(db_session, "employees.delete")).deprecated_at is None
    assert await sync_permissions(db_session, registered()) == NOTHING


async def test_the_catalogue_lists_current_permissions_with_descriptions(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    org_a: AccessRecords,
) -> None:
    trimmed = registered()
    del trimmed["employees.delete"]
    await sync_permissions(db_session, trimmed)
    caller = caller_with(grants, org_a.organization_id, permissions.PERMISSIONS_VIEW)

    items: dict[str, Any] = {}
    cursor: str | None = ""
    while cursor is not None:
        params = {"limit": 100} | ({"cursor": cursor} if cursor else {})
        response = await client.get(PERMISSIONS, headers=caller.headers, params=params)
        body = response.json()
        items |= {item["code"]: item for item in body["items"]}
        cursor = body["page"]["next_cursor"]
    assert set(items) == set(trimmed)
    reset = items["users.reset_mfa"]
    assert (reset["is_sensitive"], reset["scope_applicable"]) == (True, True)
    assert items[permissions.PERMISSIONS_VIEW]["scope_applicable"] is False
    assert reset["description_en"]
    assert reset["description_ar"] != reset["description_en"]


async def test_the_catalogue_filters_by_module(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords
) -> None:
    caller = caller_with(grants, org_a.organization_id, permissions.PERMISSIONS_VIEW)
    response = await client.get(
        PERMISSIONS, headers=caller.headers, params={"module_id": "access", "limit": 100}
    )
    codes = [item["code"] for item in response.json()["items"]]
    assert codes == sorted(d.code for d in permissions.PERMISSIONS)
