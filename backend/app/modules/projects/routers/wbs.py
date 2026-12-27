"""The work breakdown structure: `/projects/{id}/wbs` (D-136). Each change returns all of it, since
moving one part renumbers others."""

import uuid

from fastapi import APIRouter, status

from app.modules.projects.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    TAGS,
    PlanDesk,
    ViewDesk,
)
from app.modules.projects.schemas.wbs import WbsElementCreate, WbsElementUpdate, WorkBreakdown
from app.modules.projects.services.wbs import WbsService

router = APIRouter(prefix=f"{ITEM}/wbs", tags=TAGS)
ELEMENT = "/{element_id}"


@router.get("", name="projects_get_wbs")
async def get_wbs(project_id: uuid.UUID, desk: ViewDesk) -> WorkBreakdown:
    return await WbsService(desk).read(project_id)


@router.post(
    "",
    name="projects_add_wbs_element",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def add_element(
    project_id: uuid.UUID, payload: WbsElementCreate, desk: PlanDesk
) -> WorkBreakdown:
    """At most six levels deep (`409 projects.wbs_too_deep`)."""
    return await WbsService(desk).add(project_id, payload)


@router.patch(ELEMENT, name="projects_update_wbs_element", responses=CONFLICT_RESPONSES)
async def update_element(
    project_id: uuid.UUID, element_id: uuid.UUID, payload: WbsElementUpdate, desk: PlanDesk
) -> WorkBreakdown:
    """`version` is the element's."""
    return await WbsService(desk).update(project_id, element_id, payload)


@router.delete(ELEMENT, name="projects_remove_wbs_element", responses=CONFLICT_RESPONSES)
async def remove_element(
    project_id: uuid.UUID, element_id: uuid.UUID, desk: PlanDesk
) -> WorkBreakdown:
    """One with neither parts nor tasks: `409 record_in_use` otherwise."""
    return await WbsService(desk).remove(project_id, element_id)
