"""Sending a revision for approval, over the API, with the real engine (D-089, D-126, SoD-07)."""

import uuid
from decimal import Decimal
from typing import Any

import httpx
import pytest

from app.modules.approvals.tests.support import (
    approval_of,
    approvals_of,
    assignees,
    latest_approval,
)
from app.modules.sales.permissions import UPDATE, VIEW
from app.modules.sales.tests.support import QUOTATIONS, Quoting, act, days, decide, reach_of
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_needs_a_way_to_approve_quotations(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person())
    response = await act(client, quoting, manager, quotation_id, "submit")
    assert error_code(response) == (409, "sales.approval_unavailable")
    assert (await quoting.current(quotation_id)).status == "draft"


@pytest.mark.parametrize(
    ("values", "refusal"),
    [
        ({"costed": False}, (409, "sales.costs_missing")),
        ({"valid_until": days(-1)}, (409, "sales.validity_passed")),
        ({"valid_until": None}, (422, "validation_error")),
    ],
)
async def test_goes_for_approval_costed_and_valid(
    client: httpx.AsyncClient,
    quoting: Quoting,
    manager: Caller,
    values: dict[str, Any],
    refusal: tuple[int, str],
) -> None:
    await quoting.approved_by(await quoting.person())
    quotation_id = await quoting.quotation(await quoting.person(), **values)
    response = await act(client, quoting, manager, quotation_id, "submit")
    assert error_code(response) == refusal
    if refusal[0] == 422:
        assert field_errors(response) == {("valid_until", "required")}


async def test_goes_for_approval_with_something_offered(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    await quoting.approved_by(await quoting.person())
    customer_id = await quoting.office.customer(await quoting.person())
    body = {"customer_id": str(customer_id), "title": "Synthetic", "currency_code": "EGP"}
    created = await client.post(
        QUOTATIONS, json=body | {"valid_until": days(5).isoformat()}, headers=manager.headers
    )
    quotation_id = uuid.UUID(created.json()["id"])
    response = await act(client, quoting, manager, quotation_id, "submit")
    assert error_code(response) == (409, "sales.nothing_offered")


async def test_an_approved_revision_changes_no_more(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    approver = await quoting.person()
    await quoting.approved_by(approver)
    quotation_id = await quoting.quotation(await quoting.person())
    response = await act(client, quoting, manager, quotation_id, "submit")
    assert response.status_code == 200, response.text
    assert (response.json()["status"], response.json()["approval"]["status"]) == (
        "in_review",
        "in_review",
    )
    instance = await approval_of(quoting.session, quotation_id)
    number = (await quoting.reload(quotation_id)).number
    assert (instance.reference, instance.amount, instance.currency_code) == (
        f"{number} R1",
        Decimal("1000.0000"),
        "EGP",
    )
    # Beside where the requester works, which the engine adds.
    facts = {name: instance.facts[name] for name in ("margin_percent", "discount_percent")}
    assert facts == {"margin_percent": "40.00", "discount_percent": "0.00"}
    assert (await decide(client, quoting, approver, "approve")).status_code == 200
    revision = await quoting.current(quotation_id)
    assert (revision.status, revision.approved_at is not None) == ("approved", True)
    read = await client.get(f"{QUOTATIONS}/{quotation_id}", headers=manager.headers)
    assert (read.json()["status"], read.json()["approval"]["status"]) == ("approved", "approved")
    version = read.json()["version"]
    body = {"version": version, "title": "Synthetic other"}
    changed = await client.patch(f"{QUOTATIONS}/{quotation_id}", json=body, headers=manager.headers)
    assert error_code(changed) == (409, "sales.revision_locked")
    again = await act(client, quoting, manager, quotation_id, "submit")
    assert error_code(again) == (409, "invalid_state_transition")


@pytest.mark.parametrize("approver", ["owner", "sender"])
async def test_neither_whoever_sends_it_nor_its_owner_approves_it(
    client: httpx.AsyncClient, quoting: Quoting, approver: str
) -> None:
    """SoD-07: the owner prepared it and a manager sends it. A workflow that names either of them
    to approve it finds nobody."""
    people = {"owner": await quoting.person(), "sender": await quoting.person()}
    await quoting.approved_by(people[approver])
    quotation_id = await quoting.quotation(people["owner"])
    caller = quoting.caller(people["sender"], VIEW, UPDATE)
    response = await act(client, quoting, caller, quotation_id, "submit")
    assert response.status_code == 200, response.text
    instance = await approval_of(quoting.session, quotation_id)
    assert (instance.requester_user_id, instance.prepared_by_user_id) == (
        people["sender"].user_id,
        people["owner"].user_id,
    )
    assert await assignees(quoting.session, instance.id) == [None]


async def test_an_owner_who_sends_their_own_does_not_approve_it(
    client: httpx.AsyncClient, quoting: Quoting
) -> None:
    owner = await quoting.person()
    await quoting.approved_by(owner)
    quotation_id = await quoting.quotation(owner)
    caller = quoting.caller(owner, VIEW, UPDATE, over=reach_of(owner))
    response = await act(client, quoting, caller, quotation_id, "submit")
    assert response.status_code == 200, response.text
    instance = await approval_of(quoting.session, quotation_id)
    assert await assignees(quoting.session, instance.id) == [None]


async def test_returned_changed_and_sent_again_in_the_same_approval(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    approver = await quoting.person()
    await quoting.approved_by(approver)
    quotation_id = await quoting.quotation(await quoting.person())
    await act(client, quoting, manager, quotation_id, "submit")
    assert (await decide(client, quoting, approver, "return")).status_code == 200
    assert (await quoting.current(quotation_id)).status == "returned"
    version = (await quoting.reload(quotation_id)).version
    body = {"version": version, "tax_percent": "14"}
    changed = await client.patch(f"{QUOTATIONS}/{quotation_id}", json=body, headers=manager.headers)
    assert changed.status_code == 200, changed.text
    response = await act(client, quoting, manager, quotation_id, "submit")
    assert response.status_code == 200, response.text
    assert await approvals_of(quoting.session, quotation_id) == ["in_review"]
    assert (await decide(client, quoting, approver, "approve")).status_code == 200
    revision = await quoting.current(quotation_id)
    assert (revision.status, revision.total) == ("approved", Decimal("1140.0000"))


async def test_a_rejected_revision_is_revised_and_approved_on_its_own(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    approver = await quoting.person()
    await quoting.approved_by(approver)
    quotation_id = await quoting.quotation(await quoting.person())
    await act(client, quoting, manager, quotation_id, "submit")
    assert (await decide(client, quoting, approver, "reject")).status_code == 200
    revised = await act(client, quoting, manager, quotation_id, "revise")
    # The new revision hasn't gone for approval: the earlier one's isn't its own.
    assert (revised.json()["revision_no"], revised.json()["approval"]) == (2, None)
    response = await act(client, quoting, manager, quotation_id, "submit")
    assert response.status_code == 200, response.text
    assert (await decide(client, quoting, approver, "approve")).status_code == 200
    assert await approvals_of(quoting.session, quotation_id) == ["rejected", "approved"]
    statuses = [each.status for each in await quoting.revisions(quotation_id)]
    assert statuses == ["rejected", "approved"]
    number = (await quoting.reload(quotation_id)).number
    assert (await latest_approval(quoting.session, quotation_id)).reference == f"{number} R2"


async def test_withdrawn_it_is_a_draft_again_and_kept(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    await quoting.approved_by(await quoting.person(), cancellable_in_review=True)
    quotation_id = await quoting.quotation(await quoting.person())
    await act(client, quoting, manager, quotation_id, "submit")
    response = await act(client, quoting, manager, quotation_id, "withdraw", comment="Synthetic")
    assert response.status_code == 200, response.text
    assert (response.json()["status"], response.json()["approval"]["status"]) == (
        "draft",
        "cancelled",
    )
    deleted = await client.delete(f"{QUOTATIONS}/{quotation_id}", headers=manager.headers)
    assert error_code(deleted) == (409, "sales.quotation_submitted")


async def test_its_approvers_read_it_while_they_decide(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    approver = await quoting.person()
    await quoting.approved_by(approver)
    quotation_id = await quoting.quotation(await quoting.person())
    caller = quoting.caller(approver)
    url = f"{QUOTATIONS}/{quotation_id}"
    assert error_code(await client.get(url, headers=caller.headers)) == (404, "not_found")
    await act(client, quoting, manager, quotation_id, "submit")
    response = await client.get(url, headers=caller.headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["can_update"], body["can_see_costs"]) == (False, False)
    assert "margin" not in body["revision"]
    revisions = await client.get(f"{url}/revisions", headers=caller.headers)
    assert revisions.status_code == 200, revisions.text
    await decide(client, quoting, approver, "approve")
    assert error_code(await client.get(url, headers=caller.headers)) == (404, "not_found")
