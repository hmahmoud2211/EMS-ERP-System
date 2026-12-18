"""Quotations over the API: opening one, its terms, new revisions, the list, and deleting one
(D-126)."""

import re
import uuid
from decimal import Decimal
from typing import Any

import httpx
import pytest

from app.modules.sales.models import QuotationLine, QuotationSection
from app.modules.sales.permissions import CREATE, VIEW
from app.modules.sales.tests.support import QUOTATIONS, Quoting, act, days, reach_of, today
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


def opened(customer_id: uuid.UUID, **values: Any) -> dict[str, Any]:
    return (
        {"customer_id": str(customer_id), "title": "Synthetic BMS upgrade"}
        | {"currency_code": "EGP"}
        | values
    )


async def patch(
    client: httpx.AsyncClient,
    quoting: Quoting,
    caller: Caller,
    quotation_id: uuid.UUID,
    **body: Any,
) -> httpx.Response:
    version = (await quoting.reload(quotation_id)).version
    return await client.patch(
        f"{QUOTATIONS}/{quotation_id}", json={"version": version} | body, headers=caller.headers
    )


async def test_opens_a_quotation_with_a_draft_revision(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    customer_id = await quoting.office.customer(await quoting.person())
    response = await client.post(QUOTATIONS, json=opened(customer_id), headers=manager.headers)
    assert response.status_code == 201, response.text
    body = response.json()
    assert re.fullmatch(rf"QUO-{today().year}-\d{{5}}", body["number"])
    assert response.headers["location"].endswith(f"/quotations/{body['id']}")
    assert (body["status"], body["revision_no"]) == ("draft", 1)
    assert (body["customer"]["id"], body["owner"]["id"]) == (str(customer_id), str(manager.user_id))
    assert body["total"] == {"amount": "0.0000", "currency": "EGP"}
    revision = body["revision"]
    assert (revision["title"], revision["sections"], revision["valid_until"]) == (
        "Synthetic BMS upgrade",
        [],
        None,
    )
    assert body["approval"] is None
    assert (body["can_update"], body["can_delete"], body["can_see_costs"]) == (True, True, True)


async def test_names_the_customers_own_open_opportunity_and_contact(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    owner = await quoting.person()
    customer_id = await quoting.office.customer(owner)
    others = await quoting.office.opportunity(owner)
    won = await quoting.office.opportunity(owner, "Won", customer_id=customer_id)
    open_one = await quoting.office.opportunity(owner, customer_id=customer_id)
    stranger = await quoting.office.contact(await quoting.office.customer(owner))
    refused = {
        "opportunity_id": (str(others), "invalid_reference"),
        "contact_id": (str(stranger), "invalid_reference"),
        "currency_code": ("ZZZ", "invalid_reference"),
    }
    for name, (value, code) in refused.items():
        response = await client.post(
            QUOTATIONS, json=opened(customer_id, **{name: value}), headers=manager.headers
        )
        assert field_errors(response) == {(name, code)}, name
    response = await client.post(
        QUOTATIONS, json=opened(customer_id, opportunity_id=str(won)), headers=manager.headers
    )
    assert field_errors(response) == {("opportunity_id", "inactive_reference")}
    both = opened(customer_id, discount_percent="5", discount_amount="10")
    response = await client.post(QUOTATIONS, json=both, headers=manager.headers)
    assert field_errors(response) == {("discount_amount", "out_of_range")}
    contact = str(await quoting.office.contact(customer_id))
    body = opened(customer_id, opportunity_id=str(open_one), contact_id=contact)
    response = await client.post(QUOTATIONS, json=body, headers=manager.headers)
    assert response.status_code == 201, response.text
    assert response.json()["opportunity"]["id"] == str(open_one)
    assert response.json()["revision"]["contact"]["id"] == contact


async def test_the_customer_is_one_the_caller_sees_in_the_crm(
    client: httpx.AsyncClient, quoting: Quoting
) -> None:
    person = await quoting.person()
    quoting.caller(person, VIEW, CREATE)
    caller = quoting.caller(person, "crm.view", over=reach_of(person))
    theirs = await quoting.office.customer(await quoting.person())
    response = await client.post(QUOTATIONS, json=opened(theirs), headers=caller.headers)
    assert field_errors(response) == {("customer_id", "invalid_reference")}
    mine = await quoting.office.customer(person)
    response = await client.post(QUOTATIONS, json=opened(mine), headers=caller.headers)
    assert response.status_code == 201, response.text


async def test_terms_are_counted_again_and_move_the_version_on(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person())
    response = await patch(
        client,
        quoting,
        manager,
        quotation_id,
        discount_percent="10",
        tax_percent="14",
        payment_terms="Synthetic: half on order",
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["version"] == 2
    assert body["total"] == {"amount": "1026.0000", "currency": "EGP"}
    revision = body["revision"]
    assert (revision["discount_total"], revision["tax_total"]) == ("100.0000", "126.0000")
    assert (revision["margin"], revision["margin_percent"]) == ("300.0000", "33.33")
    response = await patch(client, quoting, manager, quotation_id, discount_amount="1500")
    assert field_errors(response) == {("discount_amount", "out_of_range")}
    response = await patch(
        client, quoting, manager, quotation_id, discount_percent=None, discount_amount="1500"
    )
    assert error_code(response) == (409, "sales.discount_exceeds")
    assert (await quoting.current(quotation_id)).discount_percent == Decimal(10)


@pytest.mark.parametrize("status", ["in_review", "approved", "sent", "accepted"])
async def test_only_the_owner_and_opportunity_change_once_it_went_for_approval(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, status: str
) -> None:
    owner, successor = await quoting.person(), await quoting.person()
    quotation_id = await quoting.quotation(owner, status)
    response = await patch(client, quoting, manager, quotation_id, title="Synthetic other")
    assert error_code(response) == (409, "sales.revision_locked")
    response = await patch(
        client, quoting, manager, quotation_id, owner_user_id=str(successor.user_id)
    )
    assert response.status_code == 200, response.text
    assert response.json()["owner"]["id"] == str(successor.user_id)
    assert response.json()["status"] == status


async def test_a_new_revision_copies_the_current_one_which_stays_as_it_was(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), "approved")
    response = await act(client, quoting, manager, quotation_id, "revise")
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["revision_no"], body["status"]) == (2, "draft")
    assert body["total"] == {"amount": "1000.0000", "currency": "EGP"}
    [section] = body["revision"]["sections"]
    [line] = section["lines"]
    assert (section["title"], line["description"], line["cost_amount"]) == (
        "Synthetic section",
        "Synthetic controller",
        "600.0000",
    )
    first, second = await quoting.revisions(quotation_id)
    assert (first.status, second.status) == ("superseded", "draft")
    # Each revision keeps its own bill of quantities.
    sections = await quoting.office.all(QuotationSection)
    lines = await quoting.office.all(QuotationLine)
    assert {each.revision_id for each in sections} == {first.id, second.id}
    assert {each.revision_id for each in lines} == {first.id, second.id}
    history = await client.get(f"{QUOTATIONS}/{quotation_id}/revisions", headers=manager.headers)
    assert [each["revision_no"] for each in history.json()["items"]] == [2, 1]
    old = await client.get(f"{QUOTATIONS}/{quotation_id}/revisions/1", headers=manager.headers)
    assert (old.json()["status"], old.json()["sections"][0]["title"]) == (
        "superseded",
        "Synthetic section",
    )
    missing = await client.get(f"{QUOTATIONS}/{quotation_id}/revisions/3", headers=manager.headers)
    assert error_code(missing) == (404, "not_found")


@pytest.mark.parametrize(("status", "then"), [("rejected", "rejected"), ("declined", "declined")])
async def test_a_revision_that_was_turned_down_keeps_its_status(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, status: str, then: str
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), status)
    response = await act(client, quoting, manager, quotation_id, "revise")
    assert response.status_code == 200, response.text
    assert [each.status for each in await quoting.revisions(quotation_id)] == [then, "draft"]


@pytest.mark.parametrize("status", ["draft", "in_review", "returned", "accepted"])
async def test_no_new_revision_while_one_is_worked_on_or_accepted(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller, status: str
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), status)
    response = await act(client, quoting, manager, quotation_id, "revise")
    assert error_code(response) == (409, "invalid_state_transition")


async def test_deletes_only_a_first_revision_never_sent_for_approval(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    owner = await quoting.person()
    draft = await quoting.quotation(owner)
    response = await client.delete(f"{QUOTATIONS}/{draft}", headers=manager.headers)
    assert response.status_code == 204, response.text
    assert await quoting.revisions(draft) == []
    assert await quoting.office.all(QuotationLine) == []
    revised = await quoting.quotation(owner, "rejected")
    await act(client, quoting, manager, revised, "revise")
    response = await client.delete(f"{QUOTATIONS}/{revised}", headers=manager.headers)
    assert error_code(response) == (409, "sales.quotation_submitted")


async def test_lists_by_status_customer_and_number(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    owner = await quoting.person()
    draft = await quoting.quotation(owner, title="Synthetic chiller plant")
    sent = await quoting.quotation(owner, "sent", valid_until=days(3))
    number = (await quoting.reload(sent)).number
    customer_id = (await quoting.reload(draft)).customer_id

    async def listed(**params: str) -> list[str]:
        response = await client.get(QUOTATIONS, params=params, headers=manager.headers)
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["items"]]

    assert set(await listed()) == {str(sent), str(draft)}
    assert await listed(status="sent") == [str(sent)]
    assert await listed(customer_id=str(customer_id)) == [str(draft)]
    assert await listed(q=number) == [str(sent)]
    assert await listed(q="chiller") == [str(draft)]
    response = await client.get(QUOTATIONS, params={"q": number}, headers=manager.headers)
    [item] = response.json()["items"]
    assert (item["total"], item["valid_until"]) == (
        {"amount": "1000.0000", "currency": "EGP"},
        days(3).isoformat(),
    )
