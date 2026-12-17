"""Entering leads, and following them up until they are worth pursuing or not (D-122)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.crm.models import LEAD, LeadSource
from app.modules.crm.tests.support import LEADS, SalesOffice, listed
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

FULL: dict[str, Any] = {
    "subject": "A SCADA upgrade for a pumping station",
    "company_name": "Synthetic Water Company",
    "contact_name": "Synthetic Person",
    "job_title": "Plant manager",
    "email": "person@lead.example",
    "phone": "+20 100 000 0002",
    "city": "Cairo",
    "notes": "Met at an exhibition.",
}


async def act(
    client: httpx.AsyncClient, caller: Caller, lead_id: uuid.UUID, action: str, **body: Any
) -> httpx.Response:
    url = f"{LEADS}/{lead_id}/actions/{action}"
    return await client.post(url, json={"version": 1} | body, headers=caller.headers)


async def test_enters_a_lead_with_a_number_and_whoever_follows_it_up(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    source_id = await office.entry(LeadSource, name_en="Exhibition")
    worth = {"estimated_value": "250000.50", "currency_code": "EGP"}
    body = FULL | worth | {"source_id": str(source_id)}
    response = await client.post(LEADS, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    lead = response.json()
    assert FULL.items() <= lead.items()
    assert lead["number"].startswith("LEAD-20")
    assert (lead["status"], lead["version"]) == ("new", 1)
    assert lead["value"] == {"amount": "250000.5000", "currency": "EGP"}
    assert (lead["source"]["name_en"], lead["owner"]["id"]) == ("Exhibition", str(manager.user_id))
    assert (lead["customer"], lead["opportunity"]) == (None, None)
    assert (lead["can_update"], lead["can_qualify"], lead["can_delete"]) == (True, True, True)
    read = await client.get(f"{LEADS}/{lead['id']}", headers=manager.headers)
    assert read.json() == lead


async def test_names_somebody(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    need = {"subject": "Something"}
    nobody = await client.post(LEADS, json=need, headers=manager.headers)
    assert field_errors(nobody) == {("company_name", "required"), ("contact_name", "required")}
    customer = {"customer_id": str(await office.customer(await office.person()))}
    for who in ({"company_name": "A"}, {"contact_name": "B"}, customer):
        response = await client.post(LEADS, json=need | who, headers=manager.headers)
        assert response.status_code == 201, response.text


@pytest.mark.parametrize(
    ("values", "field", "code"),
    [
        ({"source_id": str(uuid.uuid7())}, "source_id", "invalid_reference"),
        ({"customer_id": str(uuid.uuid7())}, "customer_id", "invalid_reference"),
        ({"owner_user_id": str(uuid.uuid7())}, "owner_user_id", "invalid_reference"),
        ({"estimated_value": "5"}, "currency_code", "required"),
        ({"currency_code": "EGP"}, "estimated_value", "required"),
        ({"estimated_value": "-1", "currency_code": "EGP"}, "estimated_value", "out_of_range"),
        ({"estimated_value": "1", "currency_code": "ZZZ"}, "currency_code", "invalid_reference"),
    ],
)
async def test_refuses_what_it_cannot_keep(
    client: httpx.AsyncClient, manager: Caller, values: dict[str, Any], field: str, code: str
) -> None:
    response = await client.post(LEADS, json=FULL | values, headers=manager.headers)
    assert field_errors(response) == {(field, code)}


async def test_an_inactive_customer_needs_nothing(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    customer_id = await office.customer(await office.person(), status="inactive")
    body = FULL | {"customer_id": str(customer_id)}
    response = await client.post(LEADS, json=body, headers=manager.headers)
    assert field_errors(response) == {("customer_id", "inactive_reference")}


async def test_changes_a_lead_that_somebody_works_on(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    lead_id = await office.lead(await office.person())
    changes = {"version": 1, "subject": "Another need", "city": "Giza"}
    url = f"{LEADS}/{lead_id}"
    response = await client.patch(url, json=changes, headers=manager.headers)
    body = response.json()
    assert (body["subject"], body["city"], body["version"]) == ("Another need", "Giza", 2)
    stale = await client.patch(url, json=changes, headers=manager.headers)
    assert error_code(stale) == (409, "version_conflict")
    nobody = {"version": 2, "company_name": None}
    emptied = await client.patch(url, json=nobody, headers=manager.headers)
    assert field_errors(emptied) == {("company_name", "required"), ("contact_name", "required")}


async def test_is_contacted_given_up_and_taken_up_again(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    lead_id = await office.lead(await office.person())
    contacted = await act(client, manager, lead_id, "contact")
    assert contacted.json()["status"] == "contacted"
    again = await act(client, manager, lead_id, "contact", version=2)
    assert error_code(again) == (409, "invalid_state_transition")
    nameless = await act(client, manager, lead_id, "disqualify", version=2)
    assert field_errors(nameless) == {("reason", "required")}
    given_up = await act(client, manager, lead_id, "disqualify", version=2, reason="No budget")
    body = given_up.json()
    assert (body["status"], body["disqualified_reason"]) == ("disqualified", "No budget")
    closed = await client.patch(
        f"{LEADS}/{lead_id}", json={"version": 3, "city": "Giza"}, headers=manager.headers
    )
    assert error_code(closed) == (409, "invalid_state_transition")
    reopened = (await act(client, manager, lead_id, "reopen", version=3)).json()
    assert (reopened["status"], reopened["disqualified_reason"]) == ("new", None)
    assert await audited_actions(office.session, LEAD, lead_id) == [
        "crm.lead.created",
        *["crm.lead.updated"] * 3,
    ]


async def test_deletes_one_entered_by_mistake_and_no_other(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    owner = await office.person()
    mistake, spoken_with = await office.lead(owner), await office.lead(owner)
    await office.activity(owner, lead_id=spoken_with)
    gone = await client.delete(f"{LEADS}/{mistake}", headers=manager.headers)
    assert gone.status_code == 204
    kept = await client.delete(f"{LEADS}/{spoken_with}", headers=manager.headers)
    assert error_code(kept) == (409, "record_in_use")


async def test_lists_filters_and_searches(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    owner, other = await office.person(), await office.person()
    source_id = await office.entry(LeadSource)
    first = await office.lead(owner, subject="Pumps", phone="0100 777")
    second = await office.lead(other, subject="Valves", source_id=source_id, status="contacted")
    expected: list[tuple[dict[str, str], list[uuid.UUID]]] = [
        ({}, [second, first]),
        ({"sort": "subject"}, [first, second]),
        ({"status": "new"}, [first]),
        ({"source_id": str(source_id)}, [second]),
        ({"owner_user_id": str(owner.user_id)}, [first]),
        ({"q": "valv"}, [second]),
        ({"q": "0100 777"}, [first]),
    ]
    for params, ids in expected:
        assert await listed(client, reader, LEADS, **params) == ids, params
