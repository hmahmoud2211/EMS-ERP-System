"""Every permission-checked endpoint: authentication, permission denial, and the scope it needs.

Accounts belong to the organizations where they are employed or hold a role (D-072). Only `users`
is installed here, so no account belongs anywhere: a grant limited to one organization reaches no
account, and only `all` does. Membership itself is tested in `access` (`test_memberships.py`).
"""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.router import access_rules
from app.core.permissions import require_authenticated
from app.modules.users.models import User
from app.modules.users.routers import actions, me, mfa, users
from app.modules.users.tests.conftest import ALL_PERMISSIONS
from app.modules.users.tests.endpoints import ENDPOINTS, UserEndpoint, placeholder_records
from app.modules.users.tests.factories import Account, UserRecords
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, GrantTable, caller_with
from tests.support.api import declared_routes, endpoint_id, error_code, send

each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
NOT_GROUP_WIDE = [scope for scope in DataScope if scope != DataScope.ALL]
SUCCESS = {
    "POST /api/v1/users": 201,
    "POST /api/v1/users/{id}/actions/revoke-sessions": 204,
}
# The state each action needs, so the valid request succeeds.
PRECONDITION: dict[str, dict[str, object]] = {
    "POST /api/v1/users/{id}/actions/reactivate": {"status": "suspended"},
    "POST /api/v1/users/{id}/actions/unlock": {
        "locked_until": datetime.now(UTC) + timedelta(days=365)
    },
    "POST /api/v1/users/{id}/actions/reset-mfa": {"mfa_enabled": True},
}


def test_the_matrix_covers_every_route_with_the_permission_it_declares() -> None:
    routes = declared_routes([users.router, actions.router])
    assert {(e.method, e.path): e.permission for e in ENDPOINTS} == routes
    assert len(ENDPOINTS) == 9


def test_me_routes_need_only_a_signed_in_user() -> None:
    for route in [*me.router.routes, *mfa.router.routes]:
        assert access_rules(route) == [require_authenticated]  # type: ignore[arg-type]


@each_endpoint
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: UserEndpoint) -> None:
    response = await send(
        client, endpoint, {"X-Organization-ID": str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: UserEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    organization_id: uuid.UUID,
    member: Account,
    endpoint: UserEndpoint,
) -> None:
    caller = caller_with(grants, organization_id, endpoint.permission, scope=DataScope.ALL)
    if endpoint.name in PRECONDITION:
        values = PRECONDITION[endpoint.name]
        await db_session.execute(update(User).where(User.id == member.id).values(**values))
        await db_session.commit()
    response = await send(client, endpoint, caller.headers, UserRecords(member.id))
    assert response.status_code == SUCCESS.get(endpoint.name, 200), response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    grants: GrantTable,
    organization_id: uuid.UUID,
    member: Account,
    endpoint: UserEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = caller_with(grants, organization_id, *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, UserRecords(member.id))
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
@pytest.mark.parametrize("scope", NOT_GROUP_WIDE)
async def test_a_grant_short_of_all_reaches_only_members(
    client: httpx.AsyncClient,
    grants: GrantTable,
    organization_id: uuid.UUID,
    member: Account,
    endpoint: UserEndpoint,
    scope: DataScope,
) -> None:
    """The account belongs to no organization, so it is out of reach (D-064, D-072). Creating
    needs an organization-wide grant; a narrower one changes nothing."""
    caller = caller_with(grants, organization_id, *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, UserRecords(member.id))
    organization_wide = scope is DataScope.ORGANIZATION
    if endpoint.kind == "create":
        assert response.status_code == 201 if organization_wide else 403, response.text
    elif endpoint.kind == "list":
        assert response.status_code == 200
        assert response.json()["items"] == []
    elif endpoint.method == "GET" or organization_wide:
        assert error_code(response) == (404, "not_found")
    else:
        assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_grants_in_another_organization_count_for_nothing(
    client: httpx.AsyncClient,
    grants: GrantTable,
    organization_id: uuid.UUID,
    member: Account,
    endpoint: UserEndpoint,
) -> None:
    """Group-wide grants held in organization A don't apply when the caller names organization B."""
    caller = caller_with(grants, organization_id, *ALL_PERMISSIONS, scope=DataScope.ALL)
    headers = caller.headers | {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, UserRecords(member.id))
    assert error_code(response) == (403, "permission_denied")
