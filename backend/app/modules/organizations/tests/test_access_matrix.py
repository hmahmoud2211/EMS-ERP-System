"""Every endpoint: authentication, permission denial, and organization isolation (Phase 1 exit).

Each test runs once per endpoint of the module. `endpoints.py` lists them, and the first test
checks that the list matches the module's routes and their declared permissions.
"""

import re
import uuid

import httpx
import pytest
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.router import access_rules
from app.core.permissions import RequirePermission
from app.modules.organizations.models import Branch, Department, JobPosition, Team
from app.modules.organizations.routers import ROUTERS
from app.modules.organizations.tests.conftest import ALL_PERMISSIONS, caller_with
from app.modules.organizations.tests.endpoints import (
    CREATES,
    ENDPOINTS,
    LISTS,
    RECORD_ENDPOINTS,
    Endpoint,
    endpoint_id,
)
from app.modules.organizations.tests.factories import OrgRecords
from app.modules.organizations.tests.helpers import error_code, field_errors, send, send_as
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable

each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
TENANT_MODELS = {"branch": Branch, "department": Department, "team": Team, "position": JobPosition}
TENANT_CREATES = [endpoint for endpoint in CREATES if endpoint.resource in TENANT_MODELS]
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


def _declared_routes() -> dict[tuple[str, str], str]:
    declared: dict[tuple[str, str], str] = {}
    for router in ROUTERS:
        for route in router.routes:
            assert isinstance(route, APIRoute)
            (rule,) = access_rules(route)
            assert isinstance(rule, RequirePermission)
            path = "/api/v1" + re.sub(r"\{[a-z_]+\}", "{id}", route.path)
            for method in route.methods or ():
                declared[method, path] = rule.permission
    return declared


def test_the_matrix_covers_every_route_with_the_permission_it_declares() -> None:
    assert {(e.method, e.path): e.permission for e in ENDPOINTS} == _declared_routes()
    assert len(ENDPOINTS) == 34


@each_endpoint
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: Endpoint) -> None:
    response = await send(client, endpoint, {"X-Organization-ID": str(uuid.uuid7())})
    assert error_code(response) == (401, "authentication_required")
    assert response.headers["WWW-Authenticate"] == "Bearer"


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: Endpoint
) -> None:
    response = await send(client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())})
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, grants: GrantTable, org_a: OrgRecords, endpoint: Endpoint
) -> None:
    """Every other permission of the module, even group-wide, does not stand in for this one."""
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = caller_with(grants, org_a.organization_id, *others, scope=DataScope.ALL)
    response = await send_as(client, endpoint, caller, org_a)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_has_no_role_in(
    client: httpx.AsyncClient, admin: Caller, org_b: OrgRecords, endpoint: Endpoint
) -> None:
    """Naming another organization in `X-Organization-ID` grants nothing there."""
    response = await send_as(client, endpoint, Caller(admin.user_id, org_b.organization_id), org_b)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_refuses_grants_narrower_than_the_organization(
    client: httpx.AsyncClient,
    grants: GrantTable,
    org_a: OrgRecords,
    endpoint: Endpoint,
    scope: DataScope,
) -> None:
    """Narrow scopes need the caller's placement, which arrives with P1-12; until then, deny."""
    caller = caller_with(grants, org_a.organization_id, *ALL_PERMISSIONS, scope=scope)
    response = await send_as(client, endpoint, caller, org_a)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", LISTS, ids=endpoint_id)
async def test_lists_show_only_the_active_organization(
    client: httpx.AsyncClient,
    admin: Caller,
    org_a: OrgRecords,
    org_b: OrgRecords,
    endpoint: Endpoint,
) -> None:
    response = await client.get(endpoint.url(), headers=admin.headers, params={"limit": 100})
    assert response.status_code == 200
    ids = {item["id"] for item in response.json()["items"]}
    assert ids == {str(org_a.id_of(endpoint.resource))}


def _reader(endpoint: Endpoint) -> Endpoint:
    return next(
        e for e in RECORD_ENDPOINTS if e.resource == endpoint.resource and e.method == "GET"
    )


@pytest.mark.parametrize("endpoint", RECORD_ENDPOINTS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    admin: Caller,
    admin_b: Caller,
    org_b: OrgRecords,
    endpoint: Endpoint,
) -> None:
    """Another organization's record is `404`, as if it did not exist, and stays unchanged.

    Organization status actions need the group-wide scope, so they are refused first (`403`).
    """
    response = await send_as(client, endpoint, admin, org_b)
    group_only = endpoint.resource == "organization" and "/actions/" in endpoint.path
    expected = (403, "permission_denied") if group_only else (404, "not_found")
    assert error_code(response) == expected

    record = await client.get(_reader(endpoint).url(org_b), headers=admin_b.headers)
    assert record.status_code == 200
    assert (record.json()["version"], record.json()["status"]) == (1, "active")


@pytest.mark.parametrize("endpoint", TENANT_CREATES, ids=endpoint_id)
async def test_creates_place_the_record_in_the_active_organization(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    admin_b: Caller,
    org_a: OrgRecords,
    org_b: OrgRecords,
    endpoint: Endpoint,
) -> None:
    """The organization comes from the caller's context. The body cannot name one (SECURITY §6)."""
    smuggled = (endpoint.payload(org_a) or {}) | {"organization_id": str(org_b.organization_id)}
    refused = await client.post(endpoint.url(), headers=admin.headers, json=smuggled)
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {("organization_id", "unknown_field")}

    created = await send_as(client, endpoint, admin, org_a)
    assert created.status_code == 201
    record_id = uuid.UUID(created.json()["id"])
    record = await db_session.get(TENANT_MODELS[endpoint.resource], record_id)
    assert record is not None
    assert record.organization_id == org_a.organization_id
    other = await client.get(f"{endpoint.url()}/{record_id}", headers=admin_b.headers)
    assert other.status_code == 404


FOREIGN_REFERENCES = [
    ("/api/v1/departments", "parent_id", "department"),
    ("/api/v1/departments", "branch_id", "branch"),
    ("/api/v1/teams", "department_id", "department"),
    ("/api/v1/job-positions", "department_id", "department"),
]


@pytest.mark.parametrize(("path", "field", "resource"), FOREIGN_REFERENCES)
async def test_creates_cannot_link_to_another_organizations_records(
    client: httpx.AsyncClient,
    admin: Caller,
    org_a: OrgRecords,
    org_b: OrgRecords,
    path: str,
    field: str,
    resource: str,
) -> None:
    endpoint = next(e for e in CREATES if e.path == path)
    body = (endpoint.payload(org_a) or {}) | {field: str(org_b.id_of(resource))}
    response = await client.post(path, headers=admin.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {(field, "invalid_reference")}


async def test_creating_an_organization_needs_the_group_wide_scope(
    client: httpx.AsyncClient, admin: Caller, group_admin: Caller
) -> None:
    """A new company is outside every existing organization, so an organization grant can't."""
    endpoint = next(e for e in CREATES if e.resource == "organization")
    assert error_code(await send(client, endpoint, admin.headers)) == (403, "permission_denied")
    assert (await send(client, endpoint, group_admin.headers)).status_code == 201
