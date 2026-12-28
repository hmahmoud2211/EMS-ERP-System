"""Milestones beside what the contract bills (D-136, BUSINESS_WORKFLOWS A10)."""

import uuid
from datetime import timedelta

import httpx
from sqlalchemy import text

from app.modules.projects.permissions import VIEW
from app.modules.projects.tests.support import PROJECTS, Delivery, today
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_a_milestone_is_reached_and_reopened(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    url = f"{PROJECTS}/{project_id}/milestones"
    yesterday = (today() - timedelta(days=1)).isoformat()
    body = {"name": "Synthetic delivery", "due_on": yesterday}
    added = await client.post(url, json=body, headers=manager.headers)
    assert added.status_code == 201, added.text
    [item] = added.json()["items"]
    assert (item["overdue"], item["reached_on"]) == (True, None)
    one = f"{url}/{item['id']}"
    tomorrow = (today() + timedelta(days=1)).isoformat()
    early = await client.post(
        f"{one}/actions/reach", json={"version": 1, "on": tomorrow}, headers=manager.headers
    )
    assert field_errors(early) == {("on", "out_of_range")}
    reached = await client.post(
        f"{one}/actions/reach", json={"version": 1}, headers=manager.headers
    )
    [item] = reached.json()["items"]
    assert (item["overdue"], item["reached_on"]) == (False, today().isoformat())
    for response in (
        await client.patch(one, json={"version": 2, "name": "Late"}, headers=manager.headers),
        await client.delete(one, headers=manager.headers),
    ):
        assert error_code(response) == (409, "projects.milestone_reached")
    reopened = await client.post(
        f"{one}/actions/reopen", json={"version": 2}, headers=manager.headers
    )
    assert reopened.json()["items"][0]["reached_on"] is None
    removed = await client.delete(one, headers=manager.headers)
    assert removed.json()["items"] == []


async def test_a_payment_of_the_contract_waits_for_one_milestone(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    owner = await delivery.person()
    project_id, other = await delivery.project(owner), await delivery.project(owner)
    url = f"{PROJECTS}/{project_id}/milestones"
    payments = (await client.get(url, headers=manager.headers)).json()["contract_payments"]
    assert [each["amount"]["amount"] for each in payments] == ["400.0000", "600.0000"]
    body = {
        "name": "Synthetic delivery",
        "due_on": "2030-01-31",
        "contract_milestone_id": payments[0]["id"],
    }
    linked = await client.post(url, json=body, headers=manager.headers)
    assert linked.status_code == 201, linked.text
    twice = await client.post(url, json=body, headers=manager.headers)
    assert error_code(twice) == (409, "duplicate_record")
    foreign = await client.post(
        f"{PROJECTS}/{other}/milestones", json=body, headers=manager.headers
    )
    assert field_errors(foreign) == {("contract_milestone_id", "invalid_reference")}


async def test_amounts_need_the_costs_permission(
    client: httpx.AsyncClient, delivery: Delivery
) -> None:
    project_id = await delivery.project(await delivery.person())
    caller = delivery.caller(await delivery.person(), VIEW)
    response = await client.get(f"{PROJECTS}/{project_id}/milestones", headers=caller.headers)
    payments = response.json()["contract_payments"]
    assert len(payments) == 2
    assert all("amount" not in each for each in payments)


async def test_a_payment_that_an_amendment_takes_off_leaves_the_milestone(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    url = f"{PROJECTS}/{project_id}/milestones"
    payments = (await client.get(url, headers=manager.headers)).json()["contract_payments"]
    payment_id = uuid.UUID(payments[1]["id"])
    await delivery.milestone(project_id, contract_milestone_id=payment_id)
    # As `contracts` does when an accepted variation lowers the value (G7).
    await delivery.session.execute(
        text("DELETE FROM contract_milestones WHERE id = :id"), {"id": payment_id}
    )
    await delivery.session.commit()
    read = (await client.get(url, headers=manager.headers)).json()
    assert [each["contract_milestone_id"] for each in read["items"]] == [None]
    assert len(read["contract_payments"]) == 1
