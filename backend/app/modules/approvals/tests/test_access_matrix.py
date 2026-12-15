"""Every endpoint: authentication, permission, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
"""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.access.tests.factories import AccessFactories, AccessRecords
from app.modules.approvals.routers import ROUTERS
from app.modules.approvals.tests.conftest import ALL_PERMISSIONS
from app.modules.approvals.tests.endpoints import (
    ENDPOINTS,
    ORGANIZATION_WIDE,
    ApprovalEndpoint,
    ApprovalRecords,
    approval_records,
    placeholder_records,
)
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller, GrantTable
from tests.support.api import MEMBER, declared_routes, endpoint_id, error_code, send

PROTECTED = [endpoint for endpoint in ENDPOINTS if endpoint.permission != MEMBER]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
each_protected = pytest.mark.parametrize("endpoint", PROTECTED, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(
    db_session: AsyncSession,
    factories: AccessFactories,
    org_a: AccessRecords,
    registry: ModuleRegistry,
) -> ApprovalRecords:
    return await approval_records(db_session, factories, org_a, registry)


def _approver(
    grants: GrantTable,
    records: ApprovalRecords,
    *codes: str,
    scope: DataScope = DataScope.ORGANIZATION,
) -> Caller:
    """The records' approver, who holds their task and delegation, with only `codes`."""
    grants.grant(records.approver.user_id, records.organization_id, *codes, scope=scope)
    return Caller(records.approver.user_id, records.organization_id)


def test_the_matrix_covers_every_route_with_the_permission_it_declares() -> None:
    assert {(e.method, e.path): e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 47


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: ApprovalEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: ApprovalEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient,
    grants: GrantTable,
    records: ApprovalRecords,
    endpoint: ApprovalEndpoint,
) -> None:
    caller = _approver(grants, records, endpoint.permission)
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_protected
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    grants: GrantTable,
    records: ApprovalRecords,
    endpoint: ApprovalEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = _approver(grants, records, *others, scope=DataScope.ALL)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_has_no_role_in(
    client: httpx.AsyncClient,
    grants: GrantTable,
    records: ApprovalRecords,
    org_b: AccessRecords,
    endpoint: ApprovalEndpoint,
) -> None:
    _approver(grants, records, *ALL_PERMISSIONS)
    caller = Caller(records.approver.user_id, org_b.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", [e for e in ENDPOINTS if e.kind == "record"], ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: AccessFactories,
    grants: GrantTable,
    registry: ModuleRegistry,
    records: ApprovalRecords,
    org_b: AccessRecords,
    endpoint: ApprovalEndpoint,
) -> None:
    """Another organization's record is `404`, as if it did not exist, whoever holds it there."""
    elsewhere = await approval_records(db_session, factories, org_b, registry)
    caller = _approver(grants, records, *ALL_PERMISSIONS)
    response = await send(client, endpoint, caller.headers, elsewhere)
    assert error_code(response) == (404, "not_found")


@each_protected
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant(
    client: httpx.AsyncClient,
    grants: GrantTable,
    records: ApprovalRecords,
    endpoint: ApprovalEndpoint,
    scope: DataScope,
) -> None:
    """Changes to workflows, forms and request types, and the unassigned queue, need an
    organization-wide grant. Oversight sees only requesters in reach, and here the reach is empty.
    Acting on one's own tasks, delegations and requests, and reading the set-up, need no scope."""
    caller = _approver(grants, records, endpoint.permission, scope=scope)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.name in ORGANIZATION_WIDE:
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.resource != "instance":
        assert response.status_code in {200, 201, 204}, response.text
    else:
        assert response.json()["items"] == []
