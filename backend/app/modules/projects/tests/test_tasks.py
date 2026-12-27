"""Tasks and subtasks (D-136): planned, given to members, and never waiting for each other."""

import uuid
from datetime import timedelta
from typing import Any

import httpx
import pytest

from app.modules.notifications.tests.support import told_about
from app.modules.projects.permissions import VIEW
from app.modules.projects.services import tasks as task_service
from app.modules.projects.tests.support import PROJECTS, TASKS, Delivery, today, works_on
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.jobs import dispatch


async def _add(
    client: httpx.AsyncClient, caller: Caller, project_id: uuid.UUID, **body: Any
) -> httpx.Response:
    body = {"title": "Synthetic wiring"} | body
    return await client.post(f"{PROJECTS}/{project_id}/tasks", json=body, headers=caller.headers)


async def _change(
    client: httpx.AsyncClient, caller: Caller, task_id: uuid.UUID, version: int = 1, **body: Any
) -> httpx.Response:
    return await client.patch(
        f"{TASKS}/{task_id}", json={"version": version} | body, headers=caller.headers
    )


async def test_plans_a_task_and_tells_whom_it_is_given_to(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller, registry: ModuleRegistry
) -> None:
    project_id = await delivery.project(await delivery.person())
    engineer = await delivery.person()
    await delivery.member(project_id, engineer)
    element_id = await delivery.element(project_id)
    first = await delivery.task(project_id)
    response = await _add(
        client,
        manager,
        project_id,
        element_id=str(element_id),
        planned_hours="12.50",
        due_on="2030-01-31",
        assignee_ids=[str(engineer.employee_id)],
        depends_on_ids=[str(first)],
    )
    assert response.status_code == 201, response.text
    read = response.json()
    assert response.headers["Location"].endswith(f"{TASKS}/{read['id']}")
    assert (read["status"], read["planned_hours"], read["element_id"]) == (
        "todo",
        "12.50",
        str(element_id),
    )
    assert [each["id"] for each in read["assignees"]] == [str(engineer.employee_id)]
    assert [each["id"] for each in read["depends_on"]] == [str(first)]
    needed = (await client.get(f"{TASKS}/{first}", headers=manager.headers)).json()
    assert [each["id"] for each in needed["needed_by"]] == [read["id"]]
    assert read["task_no"] == needed["task_no"] + 1
    await dispatch(delivery.session, registry)
    told = await told_about(delivery.session, uuid.UUID(read["id"]))
    assert [(each.recipient_user_id, each.link) for each in told] == [
        (engineer.user_id, f"/projects/tasks/{read['id']}")
    ]


async def test_only_members_get_tasks_and_keep_their_place_until_done(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    stranger, engineer = await delivery.person(), await delivery.person()
    member_id = await delivery.member(project_id, engineer)
    refused = await _add(client, manager, project_id, assignee_ids=[str(stranger.employee_id)])
    assert field_errors(refused) == {("assignee_ids", "invalid_reference")}
    task_id = await delivery.task(project_id, given_to=(engineer,))
    url = f"{PROJECTS}/{project_id}/members/{member_id}"
    kept = await client.delete(url, headers=manager.headers)
    assert error_code(kept) == (409, "projects.member_has_tasks")
    taken = await _change(client, manager, task_id, assignee_ids=[])
    assert taken.status_code == 200, taken.text
    assert (taken.json()["assignees"], taken.json()["version"]) == ([], 2)
    gone = await client.delete(url, headers=manager.headers)
    assert gone.status_code == 200, gone.text


async def test_tasks_never_wait_for_each_other(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    first = await delivery.task(project_id)
    second = await delivery.task(project_id, after=(first,))
    third = await delivery.task(project_id, after=(second,))
    loop = await _change(client, manager, first, depends_on_ids=[str(third)])
    assert error_code(loop) == (409, "projects.task_loop")
    itself = await _change(client, manager, first, depends_on_ids=[str(first)])
    assert field_errors(itself) == {("depends_on_ids", "invalid_reference")}
    skipping = await _change(client, manager, third, depends_on_ids=[str(first), str(second)])
    assert skipping.status_code == 200, skipping.text
    other = await delivery.task(await delivery.project(await delivery.person()))
    foreign = await _change(client, manager, first, depends_on_ids=[str(other)])
    assert field_errors(foreign) == {("depends_on_ids", "invalid_reference")}


async def test_a_task_waits_for_its_subtasks_too(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    """It is done only once they are, so neither they nor what they wait for can wait for it."""
    project_id = await delivery.project(await delivery.person())
    parent = await delivery.task(project_id)
    subtask = await delivery.task(project_id, parent_id=parent)
    after_parent = await delivery.task(project_id, after=(parent,))
    for waiting_for in (parent, after_parent):
        response = await _change(client, manager, subtask, depends_on_ids=[str(waiting_for)])
        assert error_code(response) == (409, "projects.task_loop")
    added = await _add(
        client,
        manager,
        project_id,
        parent_id=str(parent),
        depends_on_ids=[str(after_parent)],
    )
    assert error_code(added) == (409, "projects.task_loop")


async def test_subtasks_are_one_level_and_stand_where_their_task_does(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    element_id = await delivery.element(project_id)
    parent = await delivery.task(project_id)
    added = await _add(client, manager, project_id, parent_id=str(parent))
    assert added.status_code == 201, added.text
    subtask = added.json()["id"]
    below = await _add(client, manager, project_id, parent_id=subtask)
    assert field_errors(below) == {("parent_id", "invalid_reference")}
    placed = await _change(client, manager, uuid.UUID(subtask), element_id=str(element_id))
    assert field_errors(placed) == {("element_id", "invalid_reference")}
    done = await delivery.task(project_id, "done")
    late = await _add(client, manager, project_id, parent_id=str(done))
    assert error_code(late) == (409, "projects.task_finished")
    read = await client.get(f"{TASKS}/{parent}", headers=manager.headers)
    assert [each["id"] for each in read.json()["subtasks"]] == [subtask]


async def test_what_is_finished_or_needed_stays(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person())
    needed = await delivery.task(project_id)
    last = await delivery.task(project_id, after=(needed,))
    started = await delivery.task(project_id, "in_progress")
    done = await delivery.task(project_id, "done")
    for task_id in (needed, started, done):
        response = await client.delete(f"{TASKS}/{task_id}", headers=manager.headers)
        assert error_code(response) == (409, "projects.task_kept")
    gone = await client.delete(f"{TASKS}/{last}", headers=manager.headers)
    assert gone.status_code == 204, gone.text
    changed = await _change(client, manager, done, title="Late")
    assert error_code(changed) == (409, "projects.task_finished")
    waiting = await _change(client, manager, started, depends_on_ids=[str(needed)])
    assert error_code(waiting) == (409, "projects.task_waits")


async def test_a_plan_has_a_size_and_an_order(
    client: httpx.AsyncClient,
    delivery: Delivery,
    manager: Caller,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project_id = await delivery.project(await delivery.person())
    backwards = await _add(client, manager, project_id, starts_on="2030-02-01", due_on="2030-01-31")
    assert field_errors(backwards) == {("due_on", "out_of_range")}
    await delivery.task(project_id)
    monkeypatch.setattr(task_service, "MAX_TASKS", 1)
    full = await _add(client, manager, project_id)
    assert error_code(full) == (409, "projects.plan_full")


async def test_lists_the_first_due_first_and_ones_own(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    engineer = await delivery.person()
    mine, theirs = [await delivery.project(await delivery.person()) for _ in range(2)]
    await delivery.member(mine, engineer)
    later = await delivery.task(mine, due_on=today() + timedelta(days=9), given_to=(engineer,))
    late = await delivery.task(mine, due_on=today() - timedelta(days=1), title="Synthetic pump")
    hidden = await delivery.task(theirs)
    caller = delivery.caller(engineer, VIEW, over=works_on(engineer, mine))

    async def listed(url: str, who: Caller, **query: str) -> list[str]:
        response = await client.get(url, params=query, headers=who.headers)
        assert response.status_code == 200, response.text
        return [item["id"] for item in response.json()["items"]]

    assert await listed(TASKS, caller) == [str(late), str(later)]
    assert await listed(f"{TASKS}/mine", caller) == [str(later)]
    assert await listed(TASKS, caller, q="pump") == [str(late)]
    assert await listed(TASKS, manager, project_id=str(theirs)) == [str(hidden)]
    assert await listed(f"{TASKS}/mine", manager) == []


async def test_a_project_goes_with_its_whole_plan(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    engineer = await delivery.person()
    project_id = await delivery.project(engineer)
    await delivery.member(project_id, engineer)
    element_id = await delivery.element(project_id)
    await delivery.element(project_id, parent_id=element_id)
    first = await delivery.task(project_id, element_id=element_id, given_to=(engineer,))
    await delivery.task(project_id, parent_id=first)
    await delivery.task(project_id, after=(first,))
    await delivery.milestone(project_id)
    response = await client.delete(f"{PROJECTS}/{project_id}", headers=manager.headers)
    assert response.status_code == 204, response.text
