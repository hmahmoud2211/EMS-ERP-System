"""Every endpoint: authentication, its rule, organization isolation, and narrow grants (D-057).

Each test runs once per endpoint of `endpoints.py`, whose first test checks it lists every route.
Nobody changes a record they don't see, so callers here hold `crm.view` beside the endpoint's own
permission. `test_scopes.py` covers who sees which.
"""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.object_storage import ObjectStorage
from app.modules.crm.permissions import ACTIVITIES_MANAGE, CREATE, VIEW
from app.modules.crm.routers import ROUTERS
from app.modules.crm.tests.endpoints import (
    CUSTOMER_IMPORTS,
    ENDPOINTS,
    IMPORT_FILE_ID,
    OF_THE_ORGANIZATION,
    OWNED,
    CrmEndpoint,
    CrmRecords,
    crm_records,
    placeholder_records,
)
from app.modules.crm.tests.support import (
    ACTIVITIES,
    ALL_PERMISSIONS,
    CUSTOMERS,
    LEADS,
    OPPORTUNITIES,
    STAGES,
    SalesOffice,
    reach_of,
)
from tests.support.access import TEST_USER_HEADER, Caller
from tests.support.api import declared_routes, endpoint_id, error_code, field_errors, send
from tests.support.imports import as_csv, upload_csv

ON_RECORDS = [endpoint for endpoint in ENDPOINTS if endpoint.kind == "record"]
CHANGES = [e for e in OWNED if e.permission != VIEW]
each_endpoint = pytest.mark.parametrize("endpoint", ENDPOINTS, ids=endpoint_id)


@pytest.fixture
async def records(office: SalesOffice) -> CrmRecords:
    return await crm_records(office, await office.person())


def test_the_matrix_covers_every_route_with_the_rule_it_declares() -> None:
    assert {e.route: e.permission for e in ENDPOINTS} == declared_routes(ROUTERS)
    assert len(ENDPOINTS) == 53


@each_endpoint
async def test_requires_authentication(client: httpx.AsyncClient, endpoint: CrmEndpoint) -> None:
    headers = {"X-Organization-ID": str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (401, "authentication_required")


@each_endpoint
async def test_requires_an_active_organization(
    client: httpx.AsyncClient, endpoint: CrmEndpoint
) -> None:
    headers = {TEST_USER_HEADER: str(uuid.uuid7())}
    response = await send(client, endpoint, headers, placeholder_records())
    assert error_code(response) == (400, "organization_context_required")


@each_endpoint
async def test_the_rule_and_crm_view_are_enough(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    storage: ObjectStorage,
    office: SalesOffice,
    records: CrmRecords,
    endpoint: CrmEndpoint,
) -> None:
    caller = office.caller(await office.person(), VIEW, endpoint.permission)
    if endpoint.path.startswith(CUSTOMER_IMPORTS):
        content = as_csv({"customer_ref": "C1", "name_en": f"Synthetic {uuid.uuid7().hex[-8:]}"})
        await upload_csv(db_session, storage, caller, content, "crm.import", id=IMPORT_FILE_ID)
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.path == f"{STAGES}/actions/reorder":
        # The table's request doesn't name every stage: `test_stages_api.py` does.
        assert field_errors(response) == {("stage_ids", "invalid_reference")}
    else:
        assert response.status_code in {200, 201, 204}, response.text


@each_endpoint
async def test_denies_a_caller_without_the_endpoint_permission(
    client: httpx.AsyncClient, office: SalesOffice, records: CrmRecords, endpoint: CrmEndpoint
) -> None:
    others = [code for code in ALL_PERMISSIONS if code != endpoint.permission]
    caller = office.caller(await office.person(), *others)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@each_endpoint
async def test_denies_an_organization_the_caller_does_not_belong_to(
    client: httpx.AsyncClient,
    manager: Caller,
    elsewhere: SalesOffice,
    records: CrmRecords,
    endpoint: CrmEndpoint,
) -> None:
    caller = Caller(manager.user_id, elsewhere.organization_id)
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", ON_RECORDS, ids=endpoint_id)
async def test_cannot_reach_another_organizations_record(
    client: httpx.AsyncClient, manager: Caller, elsewhere: SalesOffice, endpoint: CrmEndpoint
) -> None:
    theirs = await crm_records(elsewhere, await elsewhere.person())
    response = await send(client, endpoint, manager.headers, theirs)
    assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", OWNED, ids=endpoint_id)
async def test_somebody_elses_record_looks_missing(
    client: httpx.AsyncClient, office: SalesOffice, records: CrmRecords, endpoint: CrmEndpoint
) -> None:
    person = await office.person()
    caller = office.caller(person, VIEW, endpoint.permission, over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.kind == "list":
        assert response.json()["items"] == []
    else:
        assert error_code(response) == (404, "not_found")


@pytest.mark.parametrize("endpoint", CHANGES, ids=endpoint_id)
async def test_seeing_a_record_is_not_enough_to_change_it(
    client: httpx.AsyncClient, office: SalesOffice, records: CrmRecords, endpoint: CrmEndpoint
) -> None:
    person = await office.person()
    office.caller(person, VIEW)
    caller = office.caller(person, endpoint.permission, over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("endpoint", OF_THE_ORGANIZATION, ids=endpoint_id)
async def test_a_narrow_grant_reads_the_organizations_lists_and_changes_nothing(
    client: httpx.AsyncClient, office: SalesOffice, records: CrmRecords, endpoint: CrmEndpoint
) -> None:
    person = await office.person()
    caller = office.caller(person, endpoint.permission, over=reach_of(person))
    response = await send(client, endpoint, caller.headers, records)
    if endpoint.method == "GET":
        assert response.json()["items"]
    else:
        assert error_code(response) == (403, "permission_denied")


@pytest.mark.parametrize("url", [CUSTOMERS, LEADS, OPPORTUNITIES, ACTIVITIES])
async def test_a_narrow_grant_adds_records_for_those_it_covers(
    client: httpx.AsyncClient, office: SalesOffice, url: str
) -> None:
    person, colleague, stranger = [await office.person() for _ in range(3)]
    caller = office.caller(
        person, VIEW, CREATE, ACTIVITIES_MANAGE, over=reach_of(person, colleague)
    )
    await office.stages()
    customer: dict[str, object] = {"customer_id": str(await office.customer(person))}
    call: dict[str, object] = {
        "kind": "call",
        "subject": "Synthetic",
        "scheduled_at": "2026-12-01T09:00:00Z",
    }
    for number, (owner, status) in enumerate(((None, 201), (colleague, 201), (stranger, 422))):
        bodies: dict[str, dict[str, object]] = {
            CUSTOMERS: {"name_en": f"Synthetic {number}"},
            LEADS: {"subject": "Synthetic", "company_name": "Synthetic"},
            OPPORTUNITIES: customer | {"title": "Synthetic"},
            ACTIVITIES: call | customer,
        }
        body = bodies[url]
        if owner is not None:
            body = body | {"owner_user_id": str(owner.user_id)}
        response = await client.post(url, json=body, headers=caller.headers)
        assert response.status_code == status, response.text
        if status == 422:
            assert field_errors(response) == {("owner_user_id", "invalid_reference")}
