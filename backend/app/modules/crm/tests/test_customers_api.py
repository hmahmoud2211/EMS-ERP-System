"""Adding, changing, listing, and deleting customers (D-121)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.crm.models import CUSTOMER, Customer, CustomerContact, CustomerRating
from app.modules.crm.tests.support import CUSTOMERS, SalesOffice, listed
from app.modules.finance.tests.partners import partner_of
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

FULL: dict[str, Any] = {
    "kind": "company",
    "name_en": "Synthetic Water Company",
    "name_ar": "شركة المياه التجريبية",
    "tax_registration_no": "SYN-100-200",
    "commercial_registration_no": "SYN-55",
    "email": "office@customer.example",
    "phone": "+20 100 000 0000",
    "website": "https://customer.example",
    "country_code": "EG",
    "city": "Cairo",
    "address": "1 Synthetic Street",
    "currency_code": "EGP",
    "notes": "Made up for a test.",
}


async def created(client: httpx.AsyncClient, caller: Caller, **values: Any) -> dict[str, Any]:
    body = {"name_en": "Synthetic customer"} | values
    response = await client.post(CUSTOMERS, json=body, headers=caller.headers)
    assert response.status_code == 201, response.text
    result: dict[str, Any] = response.json()
    return result


async def patched(
    client: httpx.AsyncClient, caller: Caller, customer_id: uuid.UUID | str, **values: Any
) -> httpx.Response:
    url = f"{CUSTOMERS}/{customer_id}"
    return await client.patch(url, json={"version": 1} | values, headers=caller.headers)


async def test_adds_a_customer_with_a_number_and_its_account_manager(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    segment_id = await office.entry(name_en="Utilities")
    response = await client.post(
        CUSTOMERS, json=FULL | {"segment_id": str(segment_id)}, headers=manager.headers
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert FULL.items() <= body.items()
    assert (body["number"], body["status"], body["version"]) == ("CUS-00001", "active", 1)
    assert body["owner"]["id"] == str(manager.user_id)
    assert body["segment"]["name_en"] == "Utilities"
    assert (body["primary_contact"], body["satisfaction"]) == (None, None)
    assert (body["can_update"], body["can_delete"]) == (True, True)
    assert response.headers["location"].endswith(f"{CUSTOMERS}/{body['id']}")
    read = await client.get(f"{CUSTOMERS}/{body['id']}", headers=manager.headers)
    assert read.json() == body
    assert await audited_actions(office.session, CUSTOMER, uuid.UUID(body["id"])) == [
        "crm.customer.created"
    ]


async def test_one_name_is_enough_and_none_is_not(
    client: httpx.AsyncClient, manager: Caller
) -> None:
    body = await created(client, manager, name_en=None, name_ar="عميل تجريبي", kind="individual")
    assert (body["name_en"], body["kind"], body["currency_code"]) == (None, "individual", None)
    response = await client.post(CUSTOMERS, json={}, headers=manager.headers)
    assert field_errors(response) == {("name_en", "required"), ("name_ar", "required")}
    emptied = await patched(client, manager, body["id"], name_ar=None)
    assert field_errors(emptied) == {("name_en", "required"), ("name_ar", "required")}


@pytest.mark.parametrize(
    ("values", "field", "code"),
    [
        ({"segment_id": str(uuid.uuid7())}, "segment_id", "invalid_reference"),
        ({"currency_code": "ZZZ"}, "currency_code", "invalid_reference"),
        ({"country_code": "ZZ"}, "country_code", "invalid_reference"),
        ({"owner_user_id": str(uuid.uuid7())}, "owner_user_id", "invalid_reference"),
        ({"website": "not a site"}, "website", "invalid_format"),
        ({"email": "nobody"}, "email", "invalid_format"),
        ({"kind": "government"}, "kind", "invalid_choice"),
        ({"notes": "x" * 4001}, "notes", "too_long"),
    ],
)
async def test_refuses_what_it_cannot_keep(
    client: httpx.AsyncClient, manager: Caller, values: dict[str, Any], field: str, code: str
) -> None:
    body = {"name_en": "Synthetic customer"} | values
    response = await client.post(CUSTOMERS, json=body, headers=manager.headers)
    assert response.status_code == 422, response.text
    assert field_errors(response) == {(field, code)}


async def test_a_segment_out_of_use_stays_where_it_is_and_is_not_chosen_again(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    retired = await office.entry(active=False)
    customer_id = await office.customer(await office.person(), segment_id=retired)
    kept = await patched(client, manager, customer_id, segment_id=str(retired), city="Giza")
    assert (kept.status_code, kept.json()["segment"]["id"]) == (200, str(retired))
    other = await office.customer(await office.person())
    refused = await patched(client, manager, other, segment_id=str(retired))
    assert field_errors(refused) == {("segment_id", "inactive_reference")}


async def test_the_same_tax_number_is_the_same_customer(
    client: httpx.AsyncClient, manager: Caller
) -> None:
    await created(client, manager, tax_registration_no="SYN-1")
    body = {"name_en": "Another", "tax_registration_no": "SYN-1", "allow_same_name": True}
    response = await client.post(CUSTOMERS, json=body, headers=manager.headers)
    assert error_code(response) == (409, "duplicate_record")
    assert field_errors(response) == {("tax_registration_no", "not_unique")}
    other = await created(client, manager, name_en="Another")
    changed = await patched(client, manager, other["id"], tax_registration_no="SYN-1")
    assert error_code(changed) == (409, "duplicate_record")


@pytest.mark.parametrize(
    "names",
    [
        {"name_en": "SYNTHETIC CUSTOMER"},
        {"name_en": "Another", "name_ar": "شركه الاختبار"},
        {"name_en": None, "name_ar": "شَركة الإختبار"},
    ],
)
async def test_the_same_name_is_asked_about(
    client: httpx.AsyncClient, manager: Caller, names: dict[str, Any]
) -> None:
    """Letters that a search takes for each other are the same here too."""
    first = await created(client, manager, name_ar="شركة الاختبار")
    response = await client.post(CUSTOMERS, json=names, headers=manager.headers)
    assert error_code(response) == (409, "crm.customer_exists")
    [detail] = response.json()["error"]["details"]
    assert (detail["field"], detail["params"]) == ("name", {"number": first["number"]})
    second = await created(client, manager, **names, allow_same_name=True)
    assert second["number"] != first["number"]


async def test_a_new_name_is_asked_about_too(client: httpx.AsyncClient, manager: Caller) -> None:
    await created(client, manager, name_en="First")
    second = await created(client, manager, name_en="Second")
    refused = await patched(client, manager, second["id"], name_en="first")
    assert error_code(refused) == (409, "crm.customer_exists")
    # Its own name, in another case, and its other fields, ask nothing.
    again = await patched(client, manager, second["id"], name_en="SECOND", city="Giza")
    assert (again.status_code, again.json()["name_en"]) == (200, "SECOND")
    sure = await patched(
        client, manager, second["id"], version=2, name_en="first", allow_same_name=True
    )
    assert (sure.status_code, sure.json()["name_en"]) == (200, "first")


async def test_another_organizations_customer_is_another_one(
    client: httpx.AsyncClient, manager: Caller, elsewhere: SalesOffice
) -> None:
    await elsewhere.customer(
        await elsewhere.person(), name_en="Synthetic customer", tax_registration_no="SYN-1"
    )
    assert (await created(client, manager, tax_registration_no="SYN-1"))["number"] == "CUS-00001"


async def test_changes_only_what_was_sent(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    customer = await created(client, manager, **FULL)
    response = await patched(client, manager, customer["id"], city="Alexandria", notes=None)
    body = response.json()
    assert (body["city"], body["notes"], body["version"]) == ("Alexandria", None, 2)
    assert {name for name in FULL if body[name] != FULL[name]} == {"city", "notes"}
    stale = await patched(client, manager, customer["id"], city="Aswan")
    assert error_code(stale) == (409, "version_conflict")
    assert await audited_actions(office.session, CUSTOMER, uuid.UUID(customer["id"])) == [
        "crm.customer.created",
        "crm.customer.updated",
    ]


async def test_goes_out_of_use_and_back(client: httpx.AsyncClient, manager: Caller) -> None:
    customer = await created(client, manager)
    actions = f"{CUSTOMERS}/{customer['id']}/actions"
    for version, action, status in ((1, "deactivate", "inactive"), (2, "activate", "active")):
        sent = {"json": {"version": version}, "headers": manager.headers}
        response = await client.post(f"{actions}/{action}", **sent)  # type: ignore[arg-type]
        assert (response.status_code, response.json()["status"]) == (200, status)
        again = {"json": {"version": version + 1}, "headers": manager.headers}
        repeated = await client.post(f"{actions}/{action}", **again)  # type: ignore[arg-type]
        assert error_code(repeated) == (409, "invalid_state_transition")


async def test_the_ledger_knows_it_under_its_name_and_status(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    customer = await created(client, manager, name_ar="عميل")
    partner = await partner_of(office.session, CUSTOMER, uuid.UUID(customer["id"]))
    assert (partner.partner_kind, partner.name_en, partner.name_ar, partner.status) == (
        *("customer", "Synthetic customer", "عميل"),
        "active",
    )
    await patched(client, manager, customer["id"], name_en="Renamed")
    url = f"{CUSTOMERS}/{customer['id']}/actions/deactivate"
    await client.post(url, json={"version": 2}, headers=manager.headers)
    followed = await partner_of(office.session, CUSTOMER, uuid.UUID(customer["id"]))
    assert (followed.id, followed.name_en, followed.status) == (partner.id, "Renamed", "inactive")


async def test_deletes_one_entered_by_mistake_with_what_belongs_to_it(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    customer_id = await office.customer(await office.person())
    contact_id = await office.contact(customer_id, is_primary=True)
    await office.rating(customer_id, contact_id=contact_id)
    response = await client.delete(f"{CUSTOMERS}/{customer_id}", headers=manager.headers)
    assert response.status_code == 204, response.text
    for model in (Customer, CustomerContact, CustomerRating):
        assert await office.all(model) == []
    assert (await partner_of(office.session, CUSTOMER, customer_id)).status == "inactive"
    assert await audited_actions(office.session, CUSTOMER, customer_id) == [
        "crm.customer.created",
        "crm.customer.deleted",
    ]


async def test_lists_filters_sorts_and_counts(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    owner, other = await office.person(), await office.person()
    segment_id = await office.entry()
    first = await office.customer(owner, name_en="Beta", phone="0100 555", country_code="EG")
    second = await office.customer(other, name_en="Alpha", segment_id=segment_id)
    third = await office.customer(owner, name_en="Gamma", status="inactive", kind="individual")
    expected: list[tuple[dict[str, str], list[uuid.UUID]]] = [
        ({}, [third, second, first]),
        ({"sort": "name_en"}, [second, first, third]),
        ({"status": "active"}, [second, first]),
        ({"kind": "individual"}, [third]),
        ({"segment_id": str(segment_id)}, [second]),
        ({"owner_user_id": str(owner.user_id)}, [third, first]),
        ({"country_code": "EG"}, [first]),
        ({"q": "gam"}, [third]),
        ({"q": "0100 555"}, [first]),
    ]
    for params, ids in expected:
        assert await listed(client, reader, **params) == ids, params
    counted = await client.get(
        CUSTOMERS, params={"include_total": "true", "limit": 1}, headers=reader.headers
    )
    assert counted.json()["page"]["total"] == 3


async def test_a_reader_is_told_they_cannot_change_it(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    customer_id = await office.customer(await office.person())
    body = (await client.get(f"{CUSTOMERS}/{customer_id}", headers=reader.headers)).json()
    assert (body["can_update"], body["can_delete"]) == (False, False)
