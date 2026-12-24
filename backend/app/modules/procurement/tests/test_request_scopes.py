"""Which purchase requests a narrow grant reaches (D-167, PERMISSIONS §3), and what it may ask
for."""

import uuid

import httpx
import pytest

from app.modules.documents.tests.support import Library
from app.modules.procurement.models import PURCHASE_REQUEST
from app.modules.procurement.permissions import REQUESTS_CREATE, VIEW
from app.modules.procurement.tests.support import REQUESTS, Api, PurchasingOffice, made
from app.shared.services.scope import DataScope
from tests.support.api import error_code, field_errors

SEARCH = "/api/v1/search"
LINKS = "/api/v1/document-links"


@pytest.fixture
async def body(office: PurchasingOffice) -> dict[str, object]:
    line = {"description": "Synthetic", "unit_id": str(await office.unit()), "quantity": "1"}
    return {"title": "Synthetic", "currency_code": "EGP", "lines": [line]}


async def test_an_engineer_asks_for_their_own_department_and_sees_their_own(
    client: httpx.AsyncClient, office: PurchasingOffice, body: dict[str, object]
) -> None:
    engineer = await office.person()
    theirs = await office.request((await office.person()).user_id)
    caller = office.caller(engineer, VIEW, REQUESTS_CREATE, scope=DataScope.OWN)
    api = Api(client, caller)
    own_department = str(office.staff.records.department_id)
    mine = made(await api.post(REQUESTS, **body, department_id=own_department))
    assert await api.ids(REQUESTS) == [mine["id"]]
    for response in (
        await api.get(f"{REQUESTS}/{theirs}"),
        await api.patch(f"{REQUESTS}/{theirs}", version=1, title="x"),
        await api.delete(f"{REQUESTS}/{theirs}"),
        await api.post(f"{REQUESTS}/{theirs}/actions/submit", version=1),
    ):
        assert error_code(response) == (404, "not_found")
    another = str(await office.staff.department())
    await office.session.commit()
    refused = await api.post(REQUESTS, **body, department_id=another)
    assert field_errors(refused) == {("department_id", "invalid_reference")}
    warehouse = str(await office.warehouse())
    refused = await api.post(REQUESTS, **body, warehouse_id=warehouse)
    assert field_errors(refused) == {("warehouse_id", "invalid_reference")}


async def test_a_branch_reaches_the_requests_for_its_warehouses(
    client: httpx.AsyncClient, office: PurchasingOffice, body: dict[str, object]
) -> None:
    branch_id = await office.branch()
    keeper, stranger = await office.person(), await office.person()
    here = await office.warehouse(branch_id=branch_id)
    elsewhere = await office.warehouse()
    reached = await office.request(stranger.user_id, warehouse_id=here)
    await office.request(stranger.user_id, warehouse_id=elsewhere)
    api = Api(client, office.branch_caller(keeper, branch_id, VIEW, REQUESTS_CREATE))
    assert await api.ids(REQUESTS) == [str(reached)]
    made(await api.post(REQUESTS, **body, warehouse_id=str(here)))
    refused = await api.post(REQUESTS, **body, warehouse_id=str(elsewhere))
    assert field_errors(refused) == {("warehouse_id", "invalid_reference")}


async def test_seeing_a_request_is_not_enough_to_change_it(
    reader: Api, office: PurchasingOffice, client: httpx.AsyncClient
) -> None:
    person = await office.person()
    office.caller(person, VIEW)
    api = Api(client, office.caller(person, REQUESTS_CREATE, scope=DataScope.OWN))
    request_id = await office.request((await office.person()).user_id)
    assert made(await api.get(f"{REQUESTS}/{request_id}"))["can_manage"] is False
    changed = await api.patch(f"{REQUESTS}/{request_id}", version=1, title="x")
    assert error_code(changed) == (403, "permission_denied")
    refused = await reader.patch(f"{REQUESTS}/{request_id}", version=1, title="x")
    assert error_code(refused) == (403, "permission_denied")


async def test_search_finds_only_what_the_list_shows(
    client: httpx.AsyncClient, office: PurchasingOffice
) -> None:
    engineer, stranger = await office.person(), await office.person()
    mine = await office.request(engineer.user_id, title="Synthetic gaskets")
    await office.request(stranger.user_id, title="Synthetic gaskets too")
    api = Api(client, office.caller(engineer, VIEW, scope=DataScope.OWN))
    response = await api.get(SEARCH, q="gaskets")
    assert response.status_code == 200, response.text
    assert str(mine) in response.text
    assert "gaskets too" not in response.text
    assert PURCHASE_REQUEST in response.text


async def test_a_member_without_a_grant_sees_nothing(
    client: httpx.AsyncClient, office: PurchasingOffice
) -> None:
    api = Api(client, office.caller(await office.person()))
    request_id = await office.request((await office.person()).user_id)
    assert error_code(await api.get(f"{REQUESTS}/{request_id}")) == (404, "not_found")
    assert error_code(await api.get(f"{REQUESTS}/{uuid.uuid7()}")) == (404, "not_found")


async def test_whoever_may_change_a_request_links_its_documents(
    client: httpx.AsyncClient, office: PurchasingOffice
) -> None:
    engineer = await office.person()
    mine = await office.request(engineer.user_id)
    theirs = await office.request((await office.person()).user_id)
    office.caller(engineer, VIEW, "documents.view")
    api = Api(client, office.caller(engineer, REQUESTS_CREATE, scope=DataScope.OWN))
    library = Library(office.session, office.staff, office.grants)
    document_id = str(await library.document(engineer, title="Synthetic specification"))
    body = {"record_type": PURCHASE_REQUEST, "document_id": document_id}
    refused = await api.post(LINKS, **body, record_id=str(theirs))
    assert error_code(refused) == (403, "permission_denied")
    made(await api.post(LINKS, **body, record_id=str(mine)))
    kept = await api.delete(f"{REQUESTS}/{mine}")
    assert error_code(kept) == (409, "record_in_use")
