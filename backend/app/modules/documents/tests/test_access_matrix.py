"""Every endpoint: authentication, its rule, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
Nobody reads a document without `documents.view` (or as its approver), so callers here hold it
beside the endpoint's own permission. `test_visibility.py` covers who reads which.
"""

import uuid

import httpx
import pytest

from app.modules.documents.permissions import PERMISSIONS, VIEW
from app.modules.documents.routers import ROUTERS
from app.modules.documents.tests.endpoints import (
    DOCUMENT_RESOURCES,
    ENDPOINTS,
    DocumentEndpoint,
    DocumentRecords,
    document_records,
    placeholder_records,
)
from app.modules.documents.tests.shelves import Shelves
from app.modules.documents.tests.support import Library
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import DataScope
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import MEMBER, declared_routes, endpoint_id, error_code, send

ALL_PERMISSIONS = tuple(definition.code for definition in PERMISSIONS)
PROTECTED = [endpoint for endpoint in ENDPOINTS if endpoint.permission != MEMBER]
ON_RECORDS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)
each_protected = pytest.mark.parametrize("endpoint", PROTECTED, ids=endpoint_id)
NARROW_SCOPES = [scope for scope in DataScope if scope not in {"organization", "all"}]


@pytest.fixture
async def records(library: Library, registry: ModuleRegistry, shelves: Shelves) -> DocumentRecords:
    return await document_records(library, registry, shelves)


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {(e.method, e.path): e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 33


@each_endpoint
async def test_requires_authentication(
    client: httpx.AsyncClient, endpoint: DocumentEndpoint
) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: DocumentEndpoint
) -> None:
    response = await send(
        client, endpoint, {TEST_USER_HEADER: str(uuid.uuid7())}, placeholder_records()
    )
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_rule_and_documents_view_are_enough(
    client: httpx.AsyncClient,
    library: Library,
    records: DocumentRecords,
    endpoint: DocumentEndpoint,
) -> None:
    caller = library.caller(records.librarian, VIEW, endpoint.permission)
    response = await send(client, endpoint, caller.headers, records)
    assert response.status_code in {200, 201, 204}, response.text


@each_protected
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient,
    library: Library,
    records: DocumentRecords,
    endpoint: DocumentEndpoint,
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = library.caller(records.librarian, *others)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    library: Library,
    elsewhere: Library,
    records: DocumentRecords,
    endpoint: DocumentEndpoint,
) -> None:
    library.caller(records.librarian, *ALL_PERMISSIONS)
    caller = Caller(records.librarian.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient,
    library: Library,
    elsewhere: Library,
    registry: ModuleRegistry,
    shelves: Shelves,
    records: DocumentRecords,
    endpoint: DocumentEndpoint,
) -> None:
    theirs = await document_records(elsewhere, registry, shelves)
    caller = library.caller(records.librarian, *ALL_PERMISSIONS)
    response = await send(client, endpoint, caller.headers, theirs)
    assert error_code(response) == (404, "not_found")


@each_protected
@pytest.mark.parametrize("scope", NARROW_SCOPES)
async def test_a_narrow_grant(
    client: httpx.AsyncClient,
    library: Library,
    records: DocumentRecords,
    endpoint: DocumentEndpoint,
    scope: DataScope,
) -> None:
    """Here the grants reach nobody, so a colleague's document looks missing. Creating one's own
    document needs no scope. Folders and the lists documents refer to are the organization's: a
    narrow grant reads them, and changes nothing."""
    caller = library.caller(records.librarian)
    library.grants.grant(
        caller.user_id, library.organization_id, VIEW, endpoint.permission, scope=scope
    )
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.resource not in DOCUMENT_RESOURCES and endpoint.method != "GET":
        assert error_code(response) == (403, "permission_denied")
    elif endpoint.resource not in DOCUMENT_RESOURCES or endpoint.kind == "create":
        assert response.status_code in {200, 201, 204}, response.text
    elif endpoint.kind == "list":
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize(
    "endpoint",
    [e for e in PROTECTED if e.kind == "record" and e.resource in DOCUMENT_RESOURCES],
    ids=endpoint_id,
)
async def test_reading_a_document_is_not_enough_to_change_it(
    client: httpx.AsyncClient,
    library: Library,
    records: DocumentRecords,
    endpoint: DocumentEndpoint,
) -> None:
    """The caller reads every document, but their permission for this doesn't reach its owner."""
    caller = library.caller(records.librarian, VIEW)
    library.grants.grant(
        caller.user_id, library.organization_id, endpoint.permission, scope=DataScope.OWN
    )
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")
