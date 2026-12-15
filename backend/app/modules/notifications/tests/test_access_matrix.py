"""Every endpoint: authentication, membership or permission, and organization isolation (D-057).

Most routes serve a member's own records and need no permission, so this module has its own table
in place of `tests/support/api.py`'s.
"""

import re
import uuid
from dataclasses import dataclass
from typing import Any, Final

import httpx
import pytest
from fastapi.routing import APIRoute, APIWebSocketRoute
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.router import access_rules
from app.core.permissions import RequireMembership, RequirePermission
from app.modules.notifications.permissions import MODULE_ID, TYPES_MANAGE
from app.modules.notifications.routers import ROUTERS
from app.modules.notifications.tests.support import PLAIN, Members, Switches, notification
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable
from tests.support.api import error_code

MEMBER: Final = "member"


@dataclass(frozen=True)
class Route:
    method: str
    path: str
    rule: str  # A permission, or `MEMBER`.
    body: dict[str, Any] | None = None
    # What a member with no records gets.
    expected: int = 200

    @property
    def url(self) -> str:
        return self.path.format(id=uuid.uuid7(), type_code=PLAIN.code)


_CHANGES = {"changes": [{"type_code": PLAIN.code, "channel": "email", "enabled": False}]}
_SETTING = {"enabled": True, "email_enabled": True, "push_enabled": False}
ROUTES: Final = [
    Route("GET", "/api/v1/notifications", MEMBER),
    Route("GET", "/api/v1/notifications/unread-count", MEMBER),
    Route("POST", "/api/v1/notifications/actions/read-all", MEMBER),
    Route("POST", "/api/v1/notifications/{id}/actions/read", MEMBER, expected=404),
    Route("GET", "/api/v1/me/notification-preferences", MEMBER),
    Route("PUT", "/api/v1/me/notification-preferences", MEMBER, _CHANGES),
    # The header authenticator's callers have no session, so `test_devices_api` covers success.
    Route("POST", "/api/v1/push-devices", MEMBER, {"platform": "ios", "token": "x"}, expected=403),
    Route("DELETE", "/api/v1/push-devices/{id}", MEMBER, expected=404),
    Route("GET", "/api/v1/notification-types", TYPES_MANAGE),
    Route("PUT", "/api/v1/notification-types/{type_code}", TYPES_MANAGE, _SETTING),
]
each_route = pytest.mark.parametrize("route", ROUTES, ids=lambda r: f"{r.method} {r.path}")


async def _send(client: httpx.AsyncClient, route: Route, headers: dict[str, str]) -> httpx.Response:
    return await client.request(route.method, route.url, headers=headers, json=route.body)


def _allow(grants: GrantTable, caller: Caller, route: Route) -> None:
    if route.rule != MEMBER:
        grants.grant(caller.user_id, caller.organization_id, route.rule)


def test_the_table_covers_every_route_with_the_rule_it_declares() -> None:
    declared: dict[tuple[str, str], str] = {}
    sockets = []
    for router in ROUTERS:
        for route in router.routes:
            if isinstance(route, APIWebSocketRoute):
                sockets.append(route.path)
                continue
            assert isinstance(route, APIRoute)
            (rule,) = access_rules(route)
            path = "/api/v1" + re.sub(r"\{[a-z]+_id\}", "{id}", route.path)
            (method,) = route.methods or set()
            if isinstance(rule, RequirePermission):
                declared[method, path] = rule.permission
            else:
                assert rule == RequireMembership(MODULE_ID)
                declared[method, path] = MEMBER
    assert {(r.method, r.path): r.rule for r in ROUTES} == declared
    # The live socket authenticates itself (`test_live_socket`).
    assert sockets == ["/ws"]


@each_route
async def test_requires_authentication(client: httpx.AsyncClient, route: Route) -> None:
    response = await _send(client, route, {"X-Organization-ID": str(uuid.uuid7())})
    assert error_code(response) == (401, "authentication_required")


@each_route
async def test_requires_an_active_organization(client: httpx.AsyncClient, route: Route) -> None:
    response = await _send(client, route, {TEST_USER_HEADER: str(uuid.uuid7())})
    assert error_code(response) == (400, "organization_context_required")


@each_route
async def test_the_rule_alone_is_enough(
    client: httpx.AsyncClient, grants: GrantTable, members: Members, route: Route
) -> None:
    caller = await members.caller()
    _allow(grants, caller, route)
    response = await _send(client, route, caller.headers)
    assert response.status_code == route.expected, response.text


@each_route
async def test_denies_whoever_is_not_a_member_or_lacks_the_permission(
    client: httpx.AsyncClient, members: Members, others: Members, route: Route
) -> None:
    elsewhere = await others.caller()
    caller = (
        Caller(elsewhere.user_id, members.organization_id)
        if route.rule == MEMBER
        else await members.caller()
    )
    response = await _send(client, route, caller.headers)
    assert error_code(response) == (403, "permission_denied")


@each_route
async def test_a_switched_off_module_refuses_everyone(
    client: httpx.AsyncClient,
    grants: GrantTable,
    members: Members,
    switches: Switches,
    route: Route,
) -> None:
    caller = await members.caller()
    _allow(grants, caller, route)
    switches.off.add(members.organization_id)
    response = await _send(client, route, caller.headers)
    assert error_code(response) == (403, "module_disabled")


async def test_managing_types_opens_nobodys_notifications(
    client: httpx.AsyncClient, db_session: AsyncSession, grants: GrantTable, members: Members
) -> None:
    admin, colleague = await members.caller(), await members.caller()
    grants.grant(admin.user_id, admin.organization_id, TYPES_MANAGE)
    row = await notification(db_session, members.organization_id, colleague.user_id)
    listed = await client.get("/api/v1/notifications", headers=admin.headers)
    assert listed.json()["items"] == []
    url = f"/api/v1/notifications/{row.id}/actions/read"
    assert error_code(await client.post(url, headers=admin.headers)) == (404, "not_found")
