"""Every permission-checked endpoint: authentication, permission, scope, and organization.

Settings belong to the whole organization, so a narrower grant is refused rather than narrowed.
"""

import uuid

import httpx
import pytest

from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.routers import configuration, currencies, organization, sequences
from app.modules.settings.tests.conftest import ALL_PERMISSIONS
from app.modules.settings.tests.endpoints import ENDPOINTS, SettingsEndpoint
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable, caller_with
from tests.support.api import declared_routes, error_code

each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=lambda e: e.name)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


async def _send(
    client: httpx.AsyncClient, endpoint: SettingsEndpoint, headers: dict[str, str]
) -> httpx.Response:
    return await client.request(endpoint.method, endpoint.url, headers=headers, json=endpoint.body)


def test_the_matrix_covers_every_permission_checked_route() -> None:
    expected = {(e.method, e.route): e.permission for e in ENDPOINTS}
    routers = [configuration.router, organization.router, sequences.router, currencies.router]
    assert expected == declared_routes(routers)


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: SettingsEndpoint
) -> None:
    response = await _send(client, endpoint, {"X-Organization-ID": str(uuid.uuid7())})
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: SettingsEndpoint
) -> None:
    response = await _send(client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())})
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords, endpoint: SettingsEndpoint
) -> None:
    caller = caller_with(grants, org_a.organization_id, endpoint.permission, scope=endpoint.needs)
    response = await _send(client, endpoint, caller.headers)
    assert response.status_code == endpoint.passes, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AccessRecords, endpoint: SettingsEndpoint
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = caller_with(grants, org_a.organization_id, *others, scope=DataScope.ALL)
    response = await _send(client, endpoint, caller.headers)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_has_no_role_in(
    client: httpx.AsyncClient, admin: Caller, org_b: AccessRecords, endpoint: SettingsEndpoint
) -> None:
    caller = Caller(admin.user_id, org_b.organization_id)
    response = await _send(client, endpoint, caller.headers)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_is_refused(
    client: httpx.AsyncClient,
    grants: GrantTable,
    org_a: AccessRecords,
    endpoint: SettingsEndpoint,
    scope: DataScope,
) -> None:
    caller = caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS, scope=scope)
    response = await _send(client, endpoint, caller.headers)
    assert error_code(response) == (403, "permission_denied")
