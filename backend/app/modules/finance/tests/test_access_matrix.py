"""Every endpoint: authentication, its permission, organization isolation, and narrow grants
(D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
"""

import uuid

import httpx
import pytest

from app.modules.finance.permissions import PERIODS_LOCK, PERMISSIONS, SETTINGS_MANAGE
from app.modules.finance.routers import ROUTERS
from app.modules.finance.tests.endpoints import (
    BANK_ROLE,
    ENDPOINTS,
    FinanceEndpoint,
    FinanceRecords,
    finance_records,
    placeholder_records,
)
from app.modules.finance.tests.support import ROLES, Books
from app.shared.services.scope import DataScope
from tests.support.access import STALE_AUTHENTICATION, TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, send

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)
ON_RECORDS = [each for each in ENDPOINTS if each.kind == "record"]
STEP_UP = [each for each in ENDPOINTS if each.permission in {PERIODS_LOCK, SETTINGS_MANAGE}]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(books: Books) -> FinanceRecords:
    return await finance_records(books)


def test_the_matrix_covers_every_route_with_the_permission_it_declares() -> None:
    listed = {
        (e.method, e.path.replace(BANK_ROLE, f"{ROLES}/{{id}}")): e.permission for e in ENDPOINTS
    }
    assert listed == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 40


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: FinanceEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: FinanceEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_endpoint_permission_alone_is_enough(
    client: httpx.AsyncClient, books: Books, records: FinanceRecords, endpoint: FinanceEndpoint
) -> None:
    caller = books.caller(endpoint.permission, user_id=records.preparer_id)
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, books: Books, records: FinanceRecords, endpoint: FinanceEndpoint
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = books.caller(*others, user_id=records.preparer_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_has_no_role_in(
    client: httpx.AsyncClient,
    books: Books,
    elsewhere: Books,
    records: FinanceRecords,
    endpoint: FinanceEndpoint,
) -> None:
    books.caller(*ALL_PERMISSIONS, user_id=records.preparer_id)
    caller = Caller(records.preparer_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    books: Books,
    elsewhere: Books,
    endpoint: FinanceEndpoint,
) -> None:
    theirs = await finance_records(elsewhere)
    caller = books.caller(*ALL_PERMISSIONS, user_id=theirs.preparer_id)
    response = await send(client, endpoint, caller.headers, theirs)
    assert error_code(response) == (404, "not_found")


@each_endpoint
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant_is_refused(
    client: httpx.AsyncClient,
    books: Books,
    records: FinanceRecords,
    endpoint: FinanceEndpoint,
    scope: DataScope,
) -> None:
    """The ledger is the whole organization's, for reading too."""
    caller = books.caller(*ALL_PERMISSIONS, user_id=records.preparer_id, scope=scope)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", STEP_UP, ids=endpoint_id)
async def test_sensitive_actions_need_a_recent_sign_in(
    client: httpx.AsyncClient, books: Books, records: FinanceRecords, endpoint: FinanceEndpoint
) -> None:
    caller = books.caller(endpoint.permission, user_id=records.preparer_id)
    headers = caller.headers | STALE_AUTHENTICATION
    response = await send(client, endpoint, headers, records)
    assert error_code(response) == (403, "reauthentication_required")
