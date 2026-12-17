"""The people to talk to at a customer, and how satisfied it is (D-121)."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest

from app.modules.crm.models import CustomerContact
from app.modules.crm.services import contacts
from app.modules.crm.tests.support import CUSTOMERS, SalesOffice, listed
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions


@pytest.fixture
async def customer_id(office: SalesOffice) -> uuid.UUID:
    return await office.customer(await office.person())


async def add(
    client: httpx.AsyncClient, caller: Caller, customer_id: uuid.UUID, what: str, **body: Any
) -> httpx.Response:
    url = f"{CUSTOMERS}/{customer_id}/{what}"
    return await client.post(url, json=body, headers=caller.headers)


async def test_adds_a_contact_who_shows_with_the_customer(
    client: httpx.AsyncClient, manager: Caller, customer_id: uuid.UUID
) -> None:
    values = {
        "name": "Synthetic Person",
        "job_title": "Plant manager",
        "email": "person@customer.example",
        "phone": "02 0000 0000",
        "mobile": "+20 100 000 0001",
        "is_primary": True,
    }
    response = await add(client, manager, customer_id, "contacts", **values)
    assert response.status_code == 201, response.text
    body = response.json()
    assert values.items() <= body.items()
    assert (body["active"], body["version"]) == (True, 1)
    customer = await client.get(f"{CUSTOMERS}/{customer_id}", headers=manager.headers)
    assert customer.json()["primary_contact"] == body


async def test_one_contact_at_a_time_is_the_primary_one(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller, customer_id: uuid.UUID
) -> None:
    first = await office.contact(customer_id, is_primary=True)
    second = (await add(client, manager, customer_id, "contacts", name="B", is_primary=True)).json()

    async def primary() -> list[str]:
        mine = CustomerContact.customer_id == customer_id
        return [str(c.id) for c in await office.all(CustomerContact, mine) if c.is_primary]

    assert await primary() == [second["id"]]
    url = f"{CUSTOMERS}/{customer_id}/contacts/{first}"
    again = {"version": 2, "is_primary": True}
    assert (await client.patch(url, json=again, headers=manager.headers)).status_code == 200
    assert await primary() == [str(first)]


async def test_somebody_who_left_is_not_the_primary_contact(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller, customer_id: uuid.UUID
) -> None:
    contact_id = await office.contact(customer_id, is_primary=True)
    url = f"{CUSTOMERS}/{customer_id}/contacts/{contact_id}"
    left = await client.patch(url, json={"version": 1, "active": False}, headers=manager.headers)
    assert (left.json()["active"], left.json()["is_primary"]) == (False, False)
    chosen = {"version": 2, "is_primary": True}
    still = await client.patch(url, json=chosen, headers=manager.headers)
    assert (still.status_code, still.json()["is_primary"]) == (200, False)
    stale = await client.patch(url, json={"version": 1, "name": "X"}, headers=manager.headers)
    assert error_code(stale) == (409, "version_conflict")


async def test_lists_the_primary_one_first_and_those_who_left_last(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller, customer_id: uuid.UUID
) -> None:
    left = await office.contact(customer_id, name="A", active=False)
    other = await office.contact(customer_id, name="B")
    primary = await office.contact(customer_id, name="C", is_primary=True)
    await office.contact(await office.customer(await office.person()), name="Not theirs")
    url = f"{CUSTOMERS}/{customer_id}/contacts"
    assert await listed(client, reader, url) == [primary, other, left]


async def test_a_customer_has_so_many_contacts(
    client: httpx.AsyncClient,
    office: SalesOffice,
    manager: Caller,
    customer_id: uuid.UUID,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(contacts, "MAX_CONTACTS", 1)
    await office.contact(customer_id)
    response = await add(client, manager, customer_id, "contacts", name="One too many")
    assert error_code(response) == (409, "crm.list_full")


async def test_a_contact_that_something_names_is_not_deleted(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller, customer_id: uuid.UUID
) -> None:
    named, mistake = await office.contact(customer_id), await office.contact(customer_id)
    await office.rating(customer_id, contact_id=named)
    url = f"{CUSTOMERS}/{customer_id}/contacts"
    refused = await client.delete(f"{url}/{named}", headers=manager.headers)
    assert error_code(refused) == (409, "record_in_use")
    assert (await client.delete(f"{url}/{mistake}", headers=manager.headers)).status_code == 204
    assert await audited_actions(office.session, "crm.customer_contact", mistake) == [
        "crm.customer_contact.created",
        "crm.customer_contact.deleted",
    ]


@pytest.mark.parametrize("what", ["contacts", "ratings"])
async def test_they_are_reached_through_their_own_customer(
    client: httpx.AsyncClient,
    office: SalesOffice,
    manager: Caller,
    customer_id: uuid.UUID,
    what: str,
) -> None:
    add_one = office.contact if what == "contacts" else office.rating
    record_id = await add_one(customer_id)
    other = await office.customer(await office.person())
    url = f"{CUSTOMERS}/{other}/{what}/{record_id}"
    assert error_code(await client.delete(url, headers=manager.headers)) == (404, "not_found")


async def test_asks_how_satisfied_it_is(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller, customer_id: uuid.UUID
) -> None:
    contact_id = await office.contact(customer_id, name="Synthetic Person")
    await office.rating(customer_id, score=4)
    response = await add(
        client,
        manager,
        customer_id,
        "ratings",
        score=5,
        rated_on="2026-12-10",
        contact_id=str(contact_id),
        comment="Quick answers",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert (body["score"], body["rated_on"], body["comment"]) == (5, "2026-12-10", "Quick answers")
    assert body["contact"]["name"] == "Synthetic Person"
    assert body["created_by"]["id"] == str(manager.user_id)
    page = await client.get(f"{CUSTOMERS}/{customer_id}/ratings", headers=manager.headers)
    assert [item["score"] for item in page.json()["items"]] == [5, 4]
    customer = await client.get(f"{CUSTOMERS}/{customer_id}", headers=manager.headers)
    assert customer.json()["satisfaction"] == {"average": "4.5", "count": 2}


async def test_refuses_a_rating_it_cannot_keep(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller, customer_id: uuid.UUID
) -> None:
    theirs = await office.contact(await office.customer(await office.person()))
    ahead = str((datetime.now(UTC) + timedelta(days=3)).date())
    for values, problem in (
        ({"score": 6}, ("score", "out_of_range")),
        ({"rated_on": ahead}, ("rated_on", "out_of_range")),
        ({"contact_id": str(theirs)}, ("contact_id", "invalid_reference")),
    ):
        body = {"score": 3, "rated_on": "2026-12-01"} | values
        response = await add(client, manager, customer_id, "ratings", **body)
        assert field_errors(response) == {problem}


async def test_removes_a_rating_entered_by_mistake(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller, customer_id: uuid.UUID
) -> None:
    rating_id = await office.rating(customer_id)
    url = f"{CUSTOMERS}/{customer_id}/ratings"
    assert (await client.delete(f"{url}/{rating_id}", headers=manager.headers)).status_code == 204
    assert await listed(client, manager, url) == []
