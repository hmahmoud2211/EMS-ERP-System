"""The progress of a project, worked out from its tasks (D-138)."""

import uuid

import httpx

from app.modules.projects.enums import ProjectStatus
from app.modules.projects.tests.support import PROJECTS, Delivery, act, move
from tests.support.access import Caller

REASON = {"reason": "Synthetic reason"}


async def _progress(client: httpx.AsyncClient, caller: Caller, project_id: uuid.UUID) -> int:
    """The same on the project and in the list."""
    read = await client.get(f"{PROJECTS}/{project_id}", headers=caller.headers)
    listed = await client.get(PROJECTS, headers=caller.headers)
    [item] = [each for each in listed.json()["items"] if each["id"] == str(project_id)]
    percent: int = read.json()["completion_percent"]
    assert item["completion_percent"] == percent
    return percent


async def test_follows_the_tasks_that_are_done(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    owner = await delivery.person()
    project_id = await delivery.project(owner, ProjectStatus.ACTIVE)
    # Another project's tasks count for nothing here.
    await delivery.task(await delivery.project(owner, ProjectStatus.ACTIVE), "done")
    assert await _progress(client, manager, project_id) == 0
    first, second, third = [await delivery.task(project_id, "in_progress") for _ in range(3)]
    assert await _progress(client, manager, project_id) == 0
    await move(client, manager, first, "complete")
    assert await _progress(client, manager, project_id) == 33
    await move(client, manager, second, "complete")
    assert await _progress(client, manager, project_id) == 66
    await move(client, manager, second, "reopen")
    assert await _progress(client, manager, project_id) == 33
    # What was cancelled isn't waited for.
    await move(client, manager, third, "cancel", **REASON)
    assert await _progress(client, manager, project_id) == 50


async def test_a_task_counts_by_its_subtasks(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person(), ProjectStatus.ACTIVE)
    parent = await delivery.task(project_id, "in_progress")
    await delivery.task(project_id, "done", parent_id=parent)
    subtask = await delivery.task(project_id, "in_progress", parent_id=parent)
    # One of two, and not of three.
    assert await _progress(client, manager, project_id) == 50
    await move(client, manager, subtask, "cancel", **REASON)
    assert await _progress(client, manager, project_id) == 100


async def test_a_task_whose_subtasks_were_cancelled_counts_itself(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    project_id = await delivery.project(await delivery.person(), ProjectStatus.ACTIVE)
    parent = await delivery.task(project_id, "in_progress")
    await delivery.task(project_id, "cancelled", parent_id=parent)
    assert await _progress(client, manager, project_id) == 0
    await move(client, manager, parent, "complete")
    assert await _progress(client, manager, project_id) == 100


async def test_a_completed_project_is_whole(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    """Whatever its tasks say."""
    project_id = await delivery.project(await delivery.person(), ProjectStatus.ACTIVE)
    await delivery.task(project_id)
    assert await _progress(client, manager, project_id) == 0
    completed = await act(client, delivery, manager, project_id, "complete")
    assert completed.status_code == 200, completed.text
    assert await _progress(client, manager, project_id) == 100
