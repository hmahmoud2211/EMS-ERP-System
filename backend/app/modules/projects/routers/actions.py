"""What becomes of a project: `/projects/{id}/actions/*` (D-135, BUSINESS_WORKFLOWS §9). Each
returns the project, at its new version.

    planning -start-> active -complete-> completed -close-> closed
    active -hold-> on_hold -resume-> active
    planning, active, or on_hold -cancel-> cancelled
"""

import uuid

from fastapi import APIRouter

from app.modules.projects.models import Project
from app.modules.projects.routers.common import ITEM, OPTIONS, TAGS, UpdateDesk
from app.modules.projects.schemas.projects import (
    ProjectCancel,
    ProjectHold,
    ProjectOnDay,
    ProjectRead,
)
from app.modules.projects.services.access import ProjectDesk
from app.modules.projects.services.lifecycle import ProjectLifecycle
from app.modules.projects.services.views import ProjectViews
from app.shared.schemas.base import ActionRequest

router = APIRouter(prefix=f"{ITEM}/actions", tags=TAGS)


async def _read(desk: ProjectDesk, project: Project) -> ProjectRead:
    return await ProjectViews(desk).read(project)


@router.post("/start", name="projects_start_project", **OPTIONS)
async def start_project(
    project_id: uuid.UUID, payload: ProjectOnDay, desk: UpdateDesk
) -> ProjectRead:
    return await _read(desk, await ProjectLifecycle(desk).start(project_id, payload))


@router.post("/hold", name="projects_hold_project", **OPTIONS)
async def hold_project(
    project_id: uuid.UUID, payload: ProjectHold, desk: UpdateDesk
) -> ProjectRead:
    """The work stops for now, and why."""
    return await _read(desk, await ProjectLifecycle(desk).hold(project_id, payload))


@router.post("/resume", name="projects_resume_project", **OPTIONS)
async def resume_project(
    project_id: uuid.UUID, payload: ActionRequest, desk: UpdateDesk
) -> ProjectRead:
    return await _read(desk, await ProjectLifecycle(desk).resume(project_id, payload))


@router.post("/complete", name="projects_complete_project", **OPTIONS)
async def complete_project(
    project_id: uuid.UUID, payload: ProjectOnDay, desk: UpdateDesk
) -> ProjectRead:
    """The work is done: 100 percent. It still changes until it is closed."""
    return await _read(desk, await ProjectLifecycle(desk).complete(project_id, payload))


@router.post("/close", name="projects_close_project", **OPTIONS)
async def close_project(
    project_id: uuid.UUID, payload: ProjectOnDay, desk: UpdateDesk
) -> ProjectRead:
    """For good: its analytic account goes out of use."""
    return await _read(desk, await ProjectLifecycle(desk).close(project_id, payload))


@router.post("/cancel", name="projects_cancel_project", **OPTIONS)
async def cancel_project(
    project_id: uuid.UUID, payload: ProjectCancel, desk: UpdateDesk
) -> ProjectRead:
    """For good, and why. Its contract is ended in contracts."""
    return await _read(desk, await ProjectLifecycle(desk).cancel(project_id, payload))
