"""Opportunities and their way through the pipeline (D-122)."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.crm.models import LeadSource, LostReason, OpportunityStageChange
from app.modules.crm.permissions import VIEW
from app.modules.crm.tests.support import (
    CUSTOMERS,
    OPPORTUNITIES,
    SalesOffice,
    listed,
    reach_of,
    worth,
)
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def move(
    client: httpx.AsyncClient, caller: Caller, opportunity_id: uuid.UUID, stage: uuid.UUID, **b: Any
) -> httpx.Response:
    body = {"version": 1, "stage_id": str(stage)} | b
    url = f"{OPPORTUNITIES}/{opportunity_id}/actions/move"
    return await client.post(url, json=body, headers=caller.headers)


async def test_opens_one_for_a_customer_at_the_first_stage(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages = await office.stages()
    customer_id = await office.customer(await office.person(), name_en="Synthetic Water")
    contact_id = await office.contact(customer_id)
    source_id = await office.entry(LeadSource)
    body = {
        "title": "A control room",
        "customer_id": str(customer_id),
        "contact_id": str(contact_id),
        "source_id": str(source_id),
        "estimated_value": "125000",
        "currency_code": "USD",
        "expected_close_on": "2027-03-01",
        "description": "Synthetic.",
    }
    response = await client.post(OPPORTUNITIES, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    opportunity = response.json()
    assert opportunity["number"].startswith("OPP-20")
    assert opportunity["stage"] == {
        "id": str(stages["New lead"]),
        "name_en": "New lead",
        "name_ar": "عميل محتمل جديد",
        "outcome": "open",
    }
    assert opportunity["probability"] == "10.00"
    assert opportunity["value"] == {"amount": "125000.0000", "currency": "USD"}
    assert (opportunity["customer"]["name_en"], opportunity["contact"]["id"]) == (
        "Synthetic Water",
        str(contact_id),
    )
    assert (opportunity["owner"]["id"], opportunity["closed_at"]) == (str(manager.user_id), None)
    read = await client.get(f"{OPPORTUNITIES}/{opportunity['id']}", headers=manager.headers)
    assert read.json() == opportunity
    steps = await client.get(
        f"{OPPORTUNITIES}/{opportunity['id']}/stage-changes", headers=manager.headers
    )
    [step] = steps.json()["items"]
    assert (step["from_stage"], step["to_stage"]["name_en"]) == (None, "New lead")
    assert step["created_by"]["id"] == str(manager.user_id)


async def test_refuses_what_it_cannot_refer_to(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages, owner = await office.stages(), await office.person()
    customer_id, other = await office.customer(owner), await office.customer(owner)
    left = await office.contact(customer_id, active=False)
    idle = await office.customer(owner, status="inactive")
    cases: list[tuple[dict[str, str], tuple[str, str]]] = [
        ({"customer_id": str(uuid.uuid7())}, ("customer_id", "invalid_reference")),
        ({"customer_id": str(idle)}, ("customer_id", "inactive_reference")),
        ({"contact_id": str(await office.contact(other))}, ("contact_id", "invalid_reference")),
        ({"contact_id": str(left)}, ("contact_id", "inactive_reference")),
        ({"stage_id": str(uuid.uuid7())}, ("stage_id", "invalid_reference")),
        ({"stage_id": str(stages["Lost"])}, ("stage_id", "invalid_choice")),
        ({"probability": "101"}, ("probability", "out_of_range")),
        ({"estimated_value": "5"}, ("currency_code", "required")),
    ]
    for values, problem in cases:
        body = {"title": "Synthetic", "customer_id": str(customer_id)} | values
        response = await client.post(OPPORTUNITIES, json=body, headers=manager.headers)
        assert field_errors(response) == {problem}, values


async def test_changes_one_while_it_is_open(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    opportunity_id = await office.opportunity(await office.person())
    url = f"{OPPORTUNITIES}/{opportunity_id}"
    changes = {"version": 1, "probability": "35.5", "expected_close_on": "2027-05-01"}
    body = (await client.patch(url, json=changes, headers=manager.headers)).json()
    assert (body["probability"], body["expected_close_on"]) == ("35.50", "2027-05-01")
    won = (await office.stages())["Won"]
    assert (await move(client, manager, opportunity_id, won, version=2)).status_code == 200
    closed = await client.patch(url, json={"version": 3, "title": "X"}, headers=manager.headers)
    assert error_code(closed) == (409, "invalid_state_transition")


async def test_moves_through_the_pipeline_and_keeps_every_step(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages = await office.stages()
    opportunity_id = await office.opportunity(await office.person())
    quoted = await move(client, manager, opportunity_id, stages["Quotation"], note="Sent today")
    body = quoted.json()
    assert (body["stage"]["name_en"], body["probability"]) == ("Quotation", "60.00")
    same = await move(client, manager, opportunity_id, stages["Quotation"], version=2)
    assert error_code(same) == (409, "invalid_state_transition")
    won = (await move(client, manager, opportunity_id, stages["Won"], version=2)).json()
    assert (won["stage"]["outcome"], won["probability"]) == ("won", "100.00")
    assert won["closed_at"] is not None
    reopened = await move(client, manager, opportunity_id, stages["Negotiation"], version=3)
    assert (reopened.json()["closed_at"], reopened.json()["probability"]) == (None, "80.00")
    stale = await move(client, manager, opportunity_id, stages["Won"], version=3)
    assert error_code(stale) == (409, "version_conflict")
    steps = await client.get(
        f"{OPPORTUNITIES}/{opportunity_id}/stage-changes", headers=manager.headers
    )
    assert [(s["from_stage"]["name_en"], s["note"]) for s in steps.json()["items"]] == [
        ("Won", None),
        ("Quotation", None),
        ("New lead", "Sent today"),
    ]


async def test_losing_one_needs_a_reason_and_nothing_else_has_one(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    stages = await office.stages()
    opportunity_id = await office.opportunity(await office.person())
    reason = await office.entry(LostReason, name_en="Synthetic reason")
    retired = await office.entry(LostReason, active=False)
    cases: list[tuple[str, dict[str, str], tuple[str, str]]] = [
        ("Lost", {}, ("lost_reason_id", "required")),
        ("Lost", {"lost_reason_id": str(retired)}, ("lost_reason_id", "inactive_reference")),
        ("Won", {"lost_reason_id": str(reason)}, ("lost_reason_id", "invalid_choice")),
    ]
    for stage, values, problem in cases:
        refused = await move(client, manager, opportunity_id, stages[stage], **values)
        assert field_errors(refused) == {problem}
    chosen = {"lost_reason_id": str(reason)}
    lost = (await move(client, manager, opportunity_id, stages["Lost"], **chosen)).json()
    assert (lost["lost_reason"]["name_en"], lost["probability"]) == ("Synthetic reason", "0.00")
    again = await move(client, manager, opportunity_id, stages["Negotiation"], version=2)
    assert again.json()["lost_reason"] is None


async def test_deletes_one_entered_by_mistake_and_no_other(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    owner = await office.person()
    customer_id = await office.customer(owner)
    mistake = await office.opportunity(owner)
    discussed = await office.opportunity(owner, customer_id=customer_id)
    await office.activity(owner, customer_id=customer_id, opportunity_id=discussed)
    stages = await office.stages()
    assert (await move(client, manager, mistake, stages["Qualified"])).status_code == 200
    gone = await client.delete(f"{OPPORTUNITIES}/{mistake}", headers=manager.headers)
    assert gone.status_code == 204
    assert await office.all(OpportunityStageChange) == []
    kept = await client.delete(f"{OPPORTUNITIES}/{discussed}", headers=manager.headers)
    assert error_code(kept) == (409, "record_in_use")


async def test_lists_filters_and_sorts(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    owner, other, stages = await office.person(), await office.person(), await office.stages()
    customer_id = await office.customer(owner)
    first = await office.opportunity(owner, title="Beta", customer_id=customer_id)
    second = await office.opportunity(other, "Won", title="Alpha")
    third = await office.opportunity(owner, "Quotation", title="Gamma")
    expected: list[tuple[dict[str, str], list[uuid.UUID]]] = [
        ({}, [third, second, first]),
        ({"sort": "title"}, [second, first, third]),
        ({"sort": "-probability"}, [second, third, first]),
        ({"outcome": "open"}, [third, first]),
        ({"stage_id": str(stages["Quotation"])}, [third]),
        ({"customer_id": str(customer_id)}, [first]),
        ({"owner_user_id": str(other.user_id)}, [second]),
        ({"q": "gam"}, [third]),
    ]
    for params, ids in expected:
        assert await listed(client, reader, OPPORTUNITIES, **params) == ids, params


async def test_sums_what_each_stage_holds_in_each_currency(
    client: httpx.AsyncClient, office: SalesOffice, reader: Caller
) -> None:
    owner, other = await office.person(), await office.person()
    for amount, currency in (("1000", "EGP"), ("500.5", "EGP"), ("200", "USD")):
        await office.opportunity(owner, "Quotation", **worth(amount, currency))
    await office.opportunity(owner, "Quotation")
    await office.opportunity(other, "New lead", **worth("70"))
    await office.opportunity(owner, "Won", **worth("9000"))

    async def summary(caller: Caller, **params: str) -> dict[str, Any]:
        url = f"{OPPORTUNITIES}/summary"
        response = await client.get(url, params=params, headers=caller.headers)
        assert response.status_code == 200, response.text
        body = response.json()
        stages = {each["stage"]["name_en"]: each for each in body["stages"]}
        return stages | {"open": body["open"]}

    stages = await summary(reader)
    ahead = stages.pop("open")
    assert list(stages) == list(await office.stages())
    quoted = stages["Quotation"]
    assert quoted["count"] == 4
    assert quoted["values"] == [
        {"amount": "1500.5000", "currency": "EGP"},
        {"amount": "200.0000", "currency": "USD"},
    ]
    assert quoted["weighted"] == [
        {"amount": "900.3000", "currency": "EGP"},
        {"amount": "120.0000", "currency": "USD"},
    ]
    assert (stages["Lost"]["count"], stages["Lost"]["values"]) == (0, [])
    # What was won is ahead no more.
    assert (stages["Won"]["count"], ahead["count"]) == (1, 5)
    assert ahead["values"] == [
        {"amount": "1570.5000", "currency": "EGP"},
        {"amount": "200.0000", "currency": "USD"},
    ]
    theirs = await summary(reader, owner_user_id=str(other.user_id))
    assert (theirs["New lead"]["count"], theirs["Quotation"]["count"]) == (1, 0)
    narrow = office.caller(other, VIEW, over=reach_of(other))
    assert (await summary(narrow))["Quotation"]["count"] == 0


async def test_a_customer_with_open_business_stays_in_use(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller
) -> None:
    owner = await office.person()
    pursued, asked, done_with = [await office.customer(owner) for _ in range(3)]
    await office.opportunity(owner, customer_id=pursued)
    await office.lead(owner, customer_id=asked)
    await office.opportunity(owner, "Won", customer_id=done_with)
    for customer_id, expected in (
        (pursued, (409, "crm.open_business")),
        (asked, (409, "crm.open_business")),
        (done_with, None),
    ):
        response = await client.post(
            f"{CUSTOMERS}/{customer_id}/actions/deactivate",
            json={"version": 1},
            headers=manager.headers,
        )
        if expected is None:
            assert response.status_code == 200
        else:
            assert error_code(response) == expected
    kept = await client.delete(f"{CUSTOMERS}/{done_with}", headers=manager.headers)
    assert error_code(kept) == (409, "record_in_use")


@pytest.mark.parametrize("kind", ["lead", "opportunity"])
async def test_whoever_works_on_something_of_a_customer_sees_the_customer(
    client: httpx.AsyncClient, office: SalesOffice, kind: str
) -> None:
    """They read it, and don't change it: it is its account manager's."""
    engineer, manager = await office.person(), await office.person()
    caller = office.caller(engineer, VIEW, "crm.update", over=reach_of(engineer))
    customer_id, hidden = await office.customer(manager), await office.customer(manager)
    make = office.lead if kind == "lead" else office.opportunity
    await make(engineer, customer_id=customer_id)
    await make(manager, customer_id=hidden)
    assert await listed(client, caller) == [customer_id]
    body = (await client.get(f"{CUSTOMERS}/{customer_id}", headers=caller.headers)).json()
    assert body["can_update"] is False
