"""How a task moves on (D-136), and who moves it."""

import httpx
import pytest

from app.modules.projects.enums import TASK, ProjectStatus, ProjectTaskStatus
from app.modules.projects.permissions import VIEW
from app.modules.projects.tests.support import TASKS, Delivery, move, today, works_on
from tests.support.access import Caller
from tests.support.api import error_code

REASON = {"reason": "Synthetic reason"}
ACTIONS = ("start", "block", "unblock", "complete", "reopen", "cancel")


async def test_whoever_it_is_given_to_moves_it_on(
    client: httpx.AsyncClient, delivery: Delivery
) -> None:
    engineer, colleague = await delivery.person(), await delivery.person()
    project_id = await delivery.project(await delivery.person(), ProjectStatus.ACTIVE)
    for person in (engineer, colleague):
        await delivery.member(project_id, person)
    task_id = await delivery.task(project_id, given_to=(engineer,))
    caller = delivery.caller(engineer, VIEW, over=works_on(engineer, project_id))
    other = delivery.caller(colleague, VIEW, over=works_on(colleague, project_id))
    assert error_code(await move(client, other, task_id, "start")) == (403, "permission_denied")
    steps: tuple[tuple[str, dict[str, str], str], ...] = (
        ("start", {}, "in_progress"),
        ("block", REASON, "blocked"),
        ("unblock", {}, "in_progress"),
        ("complete", {}, "done"),
        ("reopen", {}, "in_progress"),
        ("complete", {}, "done"),
    )
    for action, body, status in steps:
        response = await move(client, caller, task_id, action, **body)
        assert response.status_code == 200, response.text
        read = response.json()
        assert read["status"] == status
        assert read["status_reason"] == (REASON["reason"] if status == "blocked" else None)
        assert read["completed_on"] == (today().isoformat() if status == "done" else None)
    assert (read["can_work"], read["can_manage"]) == (True, False)
    # Planning isn't theirs.
    renamed = await client.patch(
        f"{TASKS}/{task_id}",
        json={"version": read["version"], "title": "Mine"},
        headers=caller.headers,
    )
    assert error_code(renamed) == (403, "permission_denied")


@pytest.mark.parametrize("status", list(ProjectTaskStatus))
async def test_only_what_follows_is_allowed(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller, status: ProjectTaskStatus
) -> None:
    project_id = await delivery.project(await delivery.person(), ProjectStatus.ACTIVE)
    task_id = await delivery.task(project_id, status)
    for action in set(ACTIONS) - set(TASK.actions(status)):
        body = REASON if action in {"block", "cancel"} else {}
        response = await move(client, manager, task_id, action, **body)
        assert error_code(response) == (409, "invalid_state_transition"), action


@pytest.mark.parametrize("status", [ProjectStatus.PLANNING, ProjectStatus.ON_HOLD])
async def test_work_starts_when_the_project_is_active(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller, status: ProjectStatus
) -> None:
    task_id = await delivery.task(await delivery.project(await delivery.person(), status))
    response = await move(client, manager, task_id, "start")
    assert error_code(response) == (409, "projects.project_not_active")


async def test_it_starts_after_what_it_depends_on(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person(), ProjectStatus.ACTIVE)
    first = await delivery.task(project_id, "in_progress")
    dropped = await delivery.task(project_id)
    last = await delivery.task(project_id, after=(first, dropped))
    assert error_code(await move(client, manager, last, "start")) == (409, "projects.task_waits")
    await move(client, manager, first, "complete")
    assert error_code(await move(client, manager, last, "start")) == (409, "projects.task_waits")
    await move(client, manager, dropped, "cancel", **REASON)
    started = await move(client, manager, last, "start")
    assert started.status_code == 200, started.text


async def test_it_is_done_after_its_subtasks(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person(), ProjectStatus.ACTIVE)
    parent = await delivery.task(project_id, "in_progress")
    subtask = await delivery.task(project_id, "in_progress", parent_id=parent)
    for action, body in (("complete", {}), ("cancel", REASON)):
        response = await move(client, manager, parent, action, **body)
        assert error_code(response) == (409, "projects.subtasks_open")
    for task_id in (subtask, parent):
        done = await move(client, manager, task_id, "complete")
        assert done.status_code == 200, done.text
    late = await move(client, manager, subtask, "reopen")
    assert error_code(late) == (409, "projects.task_finished")
