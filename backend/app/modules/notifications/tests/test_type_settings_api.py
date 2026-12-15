"""What an organization sends, per type: `/notification-types` (D-091)."""

from typing import Any

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import NotificationTypeSetting
from app.modules.notifications.permissions import TYPES_MANAGE
from app.modules.notifications.services.type_settings import SETTINGS_LOCK
from app.modules.notifications.tests.support import MANDATORY, PLAIN, QUIET, Members
from app.shared.services.locks import lock_key
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions
from tests.support.locks import held_advisory_locks

TYPES = "/api/v1/notification-types"
OFF = {"enabled": False, "email_enabled": False, "push_enabled": False}


@pytest.fixture
def admin(grants: GrantTable, members: Members) -> Caller:
    return caller_with(grants, members.organization_id, TYPES_MANAGE)


async def _types(client: httpx.AsyncClient, caller: Caller) -> dict[str, dict[str, Any]]:
    response = await client.get(TYPES, headers=caller.headers)
    assert response.status_code == 200, response.text
    return {item["type_code"]: item for item in response.json()}


def _url(kind: Any) -> str:
    return f"{TYPES}/{kind.code}"


async def test_lists_every_type_with_its_defaults(client: httpx.AsyncClient, admin: Caller) -> None:
    types = await _types(client, admin)
    assert types[PLAIN.code] == {
        "type_code": PLAIN.code,
        "title": "You have a new notification",
        "priority": "normal",
        "mandatory": False,
        "enabled": True,
        "email_enabled": True,
        "push_enabled": True,
        "customized": False,
    }
    assert (types[MANDATORY.code]["mandatory"], types[MANDATORY.code]["priority"]) == (True, "high")
    assert (types[QUIET.code]["email_enabled"], types[QUIET.code]["push_enabled"]) == (False, False)


async def test_saving_is_the_organizations_own_and_audited(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    others: Members,
    admin: Caller,
) -> None:
    body = {"enabled": True, "email_enabled": False, "push_enabled": True}
    saved = await client.put(_url(PLAIN), headers=admin.headers, json=body)
    assert saved.status_code == 200, saved.text
    assert saved.json() == (await _types(client, admin))[PLAIN.code]
    assert saved.json() | body == saved.json()
    assert saved.json()["customized"]
    again = await client.put(_url(PLAIN), headers=admin.headers, json=OFF)
    assert not again.json()["enabled"]
    rows = select(func.count()).select_from(NotificationTypeSetting)
    assert await db_session.scalar(rows) == 1
    neighbour = caller_with(grants, others.organization_id, TYPES_MANAGE)
    assert not (await _types(client, neighbour))[PLAIN.code]["customized"]
    row = (await db_session.execute(select(NotificationTypeSetting))).scalar_one()
    assert (row.created_by_id, row.updated_by_id) == (admin.user_id, admin.user_id)
    kind = "notifications.type_setting"
    actions = await audited_actions(db_session, kind, row.id)
    assert actions == [f"{kind}.created", f"{kind}.updated"]


async def test_two_first_saves_run_one_at_a_time(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller
) -> None:
    await client.put(_url(PLAIN), headers=admin.headers, json=OFF)
    assert lock_key(SETTINGS_LOCK, admin.organization_id) in await held_advisory_locks(db_session)


async def test_a_mandatory_type_stays_on_with_its_email(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    no_email = {"enabled": True, "email_enabled": False, "push_enabled": False}
    for body, field in ((OFF, "enabled"), (no_email, "email_enabled")):
        refused = await client.put(_url(MANDATORY), headers=admin.headers, json=body)
        assert refused.status_code == 422
        assert field_errors(refused) == {(field, "invalid_choice")}
    no_push = {"enabled": True, "email_enabled": True, "push_enabled": False}
    allowed = await client.put(_url(MANDATORY), headers=admin.headers, json=no_push)
    assert allowed.status_code == 200
    assert not allowed.json()["push_enabled"]


async def test_an_unknown_type_is_not_found(client: httpx.AsyncClient, admin: Caller) -> None:
    missing = await client.put(f"{TYPES}/tests.unknown", headers=admin.headers, json=OFF)
    assert error_code(missing) == (404, "not_found")


async def test_a_narrow_grant_is_refused(
    client: httpx.AsyncClient, grants: GrantTable, members: Members
) -> None:
    narrow = caller_with(grants, members.organization_id, TYPES_MANAGE, scope=DataScope.BRANCH)
    listed = await client.get(TYPES, headers=narrow.headers)
    saved = await client.put(_url(PLAIN), headers=narrow.headers, json=OFF)
    for response in (listed, saved):
        assert error_code(response) == (403, "permission_denied")
