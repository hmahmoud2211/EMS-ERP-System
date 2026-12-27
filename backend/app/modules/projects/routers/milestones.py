"""Milestones: `/projects/{id}/milestones` (D-136, BUSINESS_WORKFLOWS A10). Each change returns all
of them, beside what the contract bills, whose amounts need `projects.costs.view`."""

import uuid
from typing import Any, Final

from fastapi import APIRouter, status

from app.modules.projects.routers.common import ITEM, OPTIONS, TAGS, PlanDesk, ViewDesk
from app.modules.projects.schemas.milestones import (
    ProjectMilestoneCreate,
    ProjectMilestones,
    ProjectMilestoneUpdate,
)
from app.modules.projects.schemas.projects import ProjectOnDay
from app.modules.projects.services.milestones import MilestoneService
from app.shared.schemas.base import ActionRequest

router = APIRouter(prefix=f"{ITEM}/milestones", tags=TAGS)
MILESTONE: Final[str] = "/{milestone_id}"
_ADDED: Final[dict[str, Any]] = OPTIONS | {"status_code": status.HTTP_201_CREATED}


@router.get("", name="projects_list_milestones", response_model_exclude_unset=True)
async def list_milestones(project_id: uuid.UUID, desk: ViewDesk) -> ProjectMilestones:
    return await MilestoneService(desk).list(project_id)


@router.post("", name="projects_add_milestone", **_ADDED)
async def add_milestone(
    project_id: uuid.UUID, payload: ProjectMilestoneCreate, desk: PlanDesk
) -> ProjectMilestones:
    return await MilestoneService(desk).add(project_id, payload)


@router.patch(MILESTONE, name="projects_update_milestone", **OPTIONS)
async def update_milestone(
    project_id: uuid.UUID, milestone_id: uuid.UUID, payload: ProjectMilestoneUpdate, desk: PlanDesk
) -> ProjectMilestones:
    """`version` is the milestone's."""
    return await MilestoneService(desk).update(project_id, milestone_id, payload)


@router.delete(MILESTONE, name="projects_remove_milestone", **OPTIONS)
async def remove_milestone(
    project_id: uuid.UUID, milestone_id: uuid.UUID, desk: PlanDesk
) -> ProjectMilestones:
    return await MilestoneService(desk).remove(project_id, milestone_id)


@router.post(f"{MILESTONE}/actions/reach", name="projects_reach_milestone", **OPTIONS)
async def reach_milestone(
    project_id: uuid.UUID, milestone_id: uuid.UUID, payload: ProjectOnDay, desk: PlanDesk
) -> ProjectMilestones:
    """It bills nothing by itself."""
    return await MilestoneService(desk).reach(project_id, milestone_id, payload)


@router.post(f"{MILESTONE}/actions/reopen", name="projects_reopen_milestone", **OPTIONS)
async def reopen_milestone(
    project_id: uuid.UUID, milestone_id: uuid.UUID, payload: ActionRequest, desk: PlanDesk
) -> ProjectMilestones:
    return await MilestoneService(desk).reopen(project_id, milestone_id, payload)
