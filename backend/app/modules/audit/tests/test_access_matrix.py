"""Every endpoint: authentication, permission denial, and organization isolation (Phase 1 exit).

Each test runs once per endpoint of the module. `endpoints.py` lists them, and the first test
checks that the list matches the module's routes and their declared permissions.
"""

import uuid

import httpx
import pytest

from app.modules.audit.routers import ROUTERS
from app.modules.audit.tests.conftest import ALL_PERMISSIONS
from app.modules.audit.tests.endpoints import ENDPOINTS, AuditEndpoint, placeholder_records
from app.modules.audit.tests.factories import AuditRecords
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable, caller_with
from tests.support.api import declared_routes, endpoint_id, error_code, send

each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]
RECORD_ENDPOINTS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]


def test_the_matrix_covers_every_route_with_the_permission_it_declares() -> None:
    assert {(e.method, e.path): e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 7


@each_endpoint
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: AuditEndpoint) -> None:
    response = await send(
        client, endpoint, {"X-Organization-ID": str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: AuditEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AuditRecords, endpoint: AuditEndpoint
) -> None:
    caller = caller_with(grants, org_a.organization_id, endpoint.permission)
    response = await send(client, endpoint, caller.headers, org_a)
    assert response.status_code == 200, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, grants: GrantTable, org_a: AuditRecords, endpoint: AuditEndpoint
) -> None:
    """The other audit permissions, even group-wide, do not stand in for this one."""
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = caller_with(grants, org_a.organization_id, *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, org_a)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_has_no_role_in(
    client: httpx.AsyncClient, admin: Caller, org_b: AuditRecords, endpoint: AuditEndpoint
) -> None:
    response = await send(
        client, endpoint, Caller(admin.user_id, org_b.organization_id).headers, org_b
    )
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_without_a_reach_sees_nothing(
    client: httpx.AsyncClient,
    grants: GrantTable,
    org_a: AuditRecords,
    endpoint: AuditEndpoint,
    scope: DataScope,
) -> None:
    """The caller works nowhere, so no account is in reach. Verifying a chain needs an
    organization-wide grant."""
    caller = caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS, scope=scope)
    response = await send(client, endpoint, caller.headers, org_a)
    if endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.kind == "list":
        assert response.status_code == 200
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", RECORD_ENDPOINTS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient, admin: Caller, org_b: AuditRecords, endpoint: AuditEndpoint
) -> None:
    """Another organization's event, or one about an account that isn't a member, is `404`."""
    response = await send(client, endpoint, admin.headers, org_b)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", RECORD_ENDPOINTS, ids=endpoint_id)
async def test_a_group_wide_grant_reaches_every_organization(
    client: httpx.AsyncClient, group_auditor: Caller, org_b: AuditRecords, endpoint: AuditEndpoint
) -> None:
    response = await send(client, endpoint, group_auditor.headers, org_b)
    assert response.status_code == 200, response.text
