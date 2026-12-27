"""Preparing a budget, its approval, and its revisions (D-137, BUSINESS_WORKFLOWS A9)."""

import uuid
from typing import Any

import httpx

from app.modules.approvals.tests.support import Person, approval_of, assignees, latest_task, step
from app.modules.projects.enums import ProjectStatus
from app.modules.projects.permissions import BUDGETS_VIEW, VIEW
from app.modules.projects.tests.support import BUDGETS, PROJECTS, Delivery
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

LINES = [
    {"cost_type": "material", "description": "Synthetic panels", "amount": "600.50"},
    {"cost_type": "material", "amount": "100"},
    {"cost_type": "labor", "amount": "299.50"},
]


async def _create(
    client: httpx.AsyncClient, caller: Caller, project_id: uuid.UUID, **body: Any
) -> httpx.Response:
    url = f"{PROJECTS}/{project_id}/budgets"
    return await client.post(url, json={"lines": LINES} | body, headers=caller.headers)


async def _act(
    client: httpx.AsyncClient, caller: Caller, budget_id: uuid.UUID | str, action: str, **body: Any
) -> httpx.Response:
    read = await client.get(f"{BUDGETS}/{budget_id}", headers=caller.headers)
    assert read.status_code == 200, read.text
    return await client.post(
        f"{BUDGETS}/{budget_id}/actions/{action}",
        json={"version": read.json()["version"]} | body,
        headers=caller.headers,
    )


async def _decide(
    client: httpx.AsyncClient, delivery: Delivery, person: Person, action: str = "approve"
) -> None:
    task_id = await latest_task(delivery.session, person)
    response = await client.post(
        f"/api/v1/approval-tasks/{task_id}/actions/{action}",
        json={"comment": "Synthetic reason"},
        headers=delivery.caller(person, "approvals.tasks.act").headers,
    )
    assert response.status_code == 200, response.text


async def test_is_prepared_by_cost_type_and_changed_in_place(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    created = await _create(client, manager, project_id)
    assert created.status_code == 201, created.text
    read = created.json()
    assert (read["status"], read["revision_no"]) == ("draft", 1)
    assert read["total"] == {"amount": "1000.0000", "currency": "EGP"}
    assert [(each["cost_type"], each["amount"]["amount"]) for each in read["by_type"]] == [
        ("material", "700.5000"),
        ("labor", "299.5000"),
    ]
    assert error_code(await _create(client, manager, project_id)) == (
        409,
        "projects.budget_in_preparation",
    )
    url = f"{BUDGETS}/{read['id']}"
    # To the same total, which still is another version.
    swapped = [LINES[0] | {"amount": "700.50"}, LINES[2]]
    changed = await client.patch(
        url, json={"version": 1, "lines": swapped}, headers=manager.headers
    )
    assert changed.status_code == 200, changed.text
    after = changed.json()
    assert (after["total"], after["version"]) == (read["total"], 2)
    assert [each["id"] for each in after["lines"]] == [each["id"] for each in read["lines"][:2]]
    stale = await client.patch(url, json={"version": 1, "lines": LINES}, headers=manager.headers)
    assert error_code(stale) == (409, "version_conflict")
    gone = await client.delete(url, headers=manager.headers)
    assert gone.status_code == 204, gone.text


async def test_refuses_what_is_no_amount(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    for amount in ("0", "-5", "1.00001", 12.5):
        response = await _create(
            client, manager, project_id, lines=[{"cost_type": "labor", "amount": amount}]
        )
        assert response.status_code == 422, response.text
    assert (await _create(client, manager, project_id, lines=[])).status_code == 422


async def test_needs_a_way_to_approve_budgets(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    budget_id = await delivery.budget(await delivery.project(await delivery.person()))
    response = await _act(client, manager, budget_id, "submit")
    assert error_code(response) == (409, "projects.budget_approval_unavailable")


async def test_is_approved_by_somebody_else_who_reads_it_meanwhile(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    approver = await delivery.person()
    await delivery.budgets_approved_by(approver)
    project_id = await delivery.project(await delivery.person())
    budget_id = (await _create(client, manager, project_id)).json()["id"]
    url = f"{BUDGETS}/{budget_id}"
    reader = delivery.caller(approver)
    assert error_code(await client.get(url, headers=reader.headers)) == (404, "not_found")
    sent = await _act(client, manager, budget_id, "submit")
    assert sent.json()["status"] == "in_review", sent.text
    seen = await client.get(url, headers=reader.headers)
    assert seen.status_code == 200, seen.text
    assert (len(seen.json()["lines"]), seen.json()["can_manage"]) == (3, False)
    locked = await client.patch(
        url,
        json={"version": sent.json()["version"], "lines": LINES},
        headers=manager.headers,
    )
    assert error_code(locked) == (409, "projects.budget_locked")
    kept = await client.delete(url, headers=manager.headers)
    assert error_code(kept) == (409, "projects.budget_locked")
    # Its approval would outlive it.
    project = await client.delete(f"{PROJECTS}/{project_id}", headers=manager.headers)
    assert error_code(project) == (409, "projects.project_kept")
    await _decide(client, delivery, approver)
    done = (await client.get(url, headers=manager.headers)).json()
    assert (done["status"], done["approved_at"] is not None) == ("approved", True)


async def test_the_next_revision_takes_its_place_once_approved(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    approver = await delivery.person()
    await delivery.budgets_approved_by(approver)
    project_id = await delivery.project(await delivery.person())
    await delivery.budget(project_id, "approved")
    unexplained = await _create(client, manager, project_id)
    assert field_errors(unexplained) == {("reason", "required")}
    revision = await _create(client, manager, project_id, reason="Synthetic extra floor")
    assert revision.json()["revision_no"] == 2, revision.text
    budget_id = revision.json()["id"]
    wordless = await client.patch(
        f"{BUDGETS}/{budget_id}", json={"version": 1, "reason": None}, headers=manager.headers
    )
    assert field_errors(wordless) == {("reason", "required")}
    standing = f"{PROJECTS}/{project_id}/budget"
    await _act(client, manager, budget_id, "submit")
    read = (await client.get(standing, headers=manager.headers)).json()
    assert (read["approved"]["revision_no"], read["in_preparation"]["revision_no"]) == (1, 2)
    await _decide(client, delivery, approver)
    read = (await client.get(standing, headers=manager.headers)).json()
    assert (read["approved"]["revision_no"], read["in_preparation"]) == (2, None)
    revisions = await client.get(f"{PROJECTS}/{project_id}/budgets", headers=manager.headers)
    assert [(each["revision_no"], each["status"]) for each in revisions.json()] == [
        (2, "approved"),
        (1, "superseded"),
    ]


async def test_comes_back_goes_again_or_is_withdrawn_or_rejected(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    approver = await delivery.person()
    await delivery.budgets_approved_by(approver)
    project_id = await delivery.project(await delivery.person())
    budget_id = (await _create(client, manager, project_id)).json()["id"]
    await _act(client, manager, budget_id, "submit")
    await _decide(client, delivery, approver, "return")
    changed = await client.patch(
        f"{BUDGETS}/{budget_id}",
        json={"version": 3, "lines": LINES[:1]},
        headers=manager.headers,
    )
    assert changed.json()["status"] == "returned", changed.text
    withdrawn = await _act(client, manager, budget_id, "withdraw")
    assert withdrawn.json()["status"] == "draft", withdrawn.text
    await _act(client, manager, budget_id, "submit")
    await _decide(client, delivery, approver, "return")
    again = await _act(client, manager, budget_id, "submit")
    assert again.json()["status"] == "in_review", again.text
    await _decide(client, delivery, approver, "reject")
    rejected = await _act(client, manager, budget_id, "submit")
    assert error_code(rejected) == (409, "invalid_state_transition")
    # Another may be prepared.
    assert (await _create(client, manager, project_id)).json()["revision_no"] == 2


async def test_a_workflow_finds_the_projects_manager(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    await delivery.budgets_approved_by(step(1, "projects.project_manager"))
    leads = await delivery.person()
    budget_id = (await _create(client, manager, await delivery.project(leads))).json()["id"]
    sent = await _act(client, manager, budget_id, "submit")
    assert sent.status_code == 200, sent.text
    instance = await approval_of(delivery.session, uuid.UUID(budget_id))
    assert await assignees(delivery.session, instance.id) == [leads.user_id]


async def test_whoever_wrote_it_does_not_approve_it(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    writer = await delivery.person()
    await delivery.budgets_approved_by(writer)
    project_id = await delivery.project(await delivery.person())
    writes = delivery.caller(writer, VIEW, BUDGETS_VIEW, "projects.budgets.manage")
    budget_id = (await _create(client, writes, project_id)).json()["id"]
    sent = await _act(client, manager, budget_id, "submit")
    assert sent.status_code == 200, sent.text
    instance = await approval_of(delivery.session, uuid.UUID(budget_id))
    assert writer.user_id not in await assignees(delivery.session, instance.id)


async def test_a_workflow_routes_by_how_much_it_changes(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    """The second step is for a rise above 50.00, so a smaller one ends with the first."""
    first, second = await delivery.person(), await delivery.person()
    config = {"user_id": str(second.user_id)}
    condition = {"field": "change", "op": "gt", "value": "50"}
    await delivery.budgets_approved_by(
        step(1, "specific_user", {"user_id": str(first.user_id)}),
        step(2, "specific_user", config, condition=condition),
    )
    outcomes = []
    for amount in ("1050.00", "1050.01"):
        project_id = await delivery.project(await delivery.person())
        await delivery.budget(project_id, "approved")
        lines = [{"cost_type": "labor", "amount": amount}]
        created = await _create(client, manager, project_id, lines=lines, reason="Synthetic")
        await _act(client, manager, created.json()["id"], "submit")
        await _decide(client, delivery, first)
        url = f"{BUDGETS}/{created.json()['id']}"
        outcomes.append((await client.get(url, headers=manager.headers)).json()["status"])
    assert outcomes == ["approved", "in_review"]


async def test_seeing_the_project_is_not_enough(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    budget_id = await delivery.budget(project_id)
    caller = delivery.caller(await delivery.person(), VIEW)
    for url in (f"{PROJECTS}/{project_id}/budget", f"{BUDGETS}/{budget_id}"):
        response = await client.get(url, headers=caller.headers)
        assert error_code(response) == (403, "permission_denied")
    project = await client.get(f"{PROJECTS}/{project_id}", headers=caller.headers)
    assert project.json()["can_see_budget"] is False


async def test_a_project_that_is_over_keeps_its_budget(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person(), ProjectStatus.CLOSED)
    assert error_code(await _create(client, manager, project_id)) == (409, "projects.project_over")
    budget_id = await delivery.budget(project_id)
    response = await _act(client, manager, budget_id, "submit")
    assert error_code(response) == (409, "projects.project_over")


async def test_a_draft_goes_with_its_project(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    await delivery.budget(project_id)
    response = await client.delete(f"{PROJECTS}/{project_id}", headers=manager.headers)
    assert response.status_code == 204, response.text
