"""How a task moves on: `/project-tasks/{id}/actions/*` (D-136). Each returns the task, at its new
version.

    todo -start-> in_progress -complete-> done -reopen-> in_progress
    in_progress -block-> blocked -unblock-> in_progress
    todo, in_progress, or blocked -cancel-> cancelled

Seeing the project opens these routes, and the service lets through whoever the task is given to, or
whoever plans the project (`403` otherwise). Only the latter cancel.
"""

import uuid

from fastapi import APIRouter

from app.modules.projects.models import ProjectTask
from app.modules.projects.routers.common import CONFLICT_RESPONSES, TAGS, TASK, PlanDesk, ViewDesk
from app.modules.projects.schemas.projects import ProjectOnDay
from app.modules.projects.schemas.tasks import ProjectTaskRead, ProjectTaskStop
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.task_access import TaskDesk
from app.modules.projects.services.task_lifecycle import TaskLifecycle
from app.modules.projects.services.task_views import TaskViews
from app.shared.schemas.base import ActionRequest

router = APIRouter(prefix=f"{TASK}/actions", tags=TAGS, responses=CONFLICT_RESPONSES)


def _moves(desk: ProjectDesk) -> TaskLifecycle:
    return TaskLifecycle(TaskDesk(desk))


async def _read(desk: ProjectDesk, task: ProjectTask) -> ProjectTaskRead:
    return await TaskViews(TaskDesk(desk)).read(task)


@router.post("/start", name="projects_start_task")
async def start_task(task_id: uuid.UUID, payload: ProjectOnDay, desk: ViewDesk) -> ProjectTaskRead:
    """Once the project is active (`409 projects.project_not_active`), and what it depends on is
    finished (`409 projects.task_waits`)."""
    return await _read(desk, await _moves(desk).start(task_id, payload))


@router.post("/block", name="projects_block_task")
async def block_task(
    task_id: uuid.UUID, payload: ProjectTaskStop, desk: ViewDesk
) -> ProjectTaskRead:
    return await _read(desk, await _moves(desk).block(task_id, payload))


@router.post("/unblock", name="projects_unblock_task")
async def unblock_task(
    task_id: uuid.UUID, payload: ActionRequest, desk: ViewDesk
) -> ProjectTaskRead:
    return await _read(desk, await _moves(desk).unblock(task_id, payload))


@router.post("/complete", name="projects_complete_task")
async def complete_task(
    task_id: uuid.UUID, payload: ProjectOnDay, desk: ViewDesk
) -> ProjectTaskRead:
    """Once its subtasks are finished (`409 projects.subtasks_open`)."""
    return await _read(desk, await _moves(desk).complete(task_id, payload))


@router.post("/reopen", name="projects_reopen_task")
async def reopen_task(
    task_id: uuid.UUID, payload: ActionRequest, desk: ViewDesk
) -> ProjectTaskRead:
    return await _read(desk, await _moves(desk).reopen(task_id, payload))


@router.post("/cancel", name="projects_cancel_task")
async def cancel_task(
    task_id: uuid.UUID, payload: ProjectTaskStop, desk: PlanDesk
) -> ProjectTaskRead:
    """For good, and why. What depends on it no longer waits."""
    return await _read(desk, await _moves(desk).cancel(task_id, payload))
