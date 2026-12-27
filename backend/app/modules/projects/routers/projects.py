"""Projects: `/projects` (D-135). The scope of the caller's permission says which."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.projects.repositories.specs import PROJECT_SPEC
from app.modules.projects.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    OPTIONS,
    TAGS,
    CreateDesk,
    DeleteDesk,
    UpdateDesk,
    ViewDesk,
)
from app.modules.projects.schemas.projects import (
    ProjectCreate,
    ProjectListItem,
    ProjectRead,
    ProjectUpdate,
)
from app.modules.projects.services.projects import ProjectService
from app.modules.projects.services.views import ProjectViews
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(PROJECT_SPEC)


@router.get("/projects", name="projects_list_projects", openapi_extra=list_query.openapi_extra)
async def list_projects(
    desk: ViewDesk, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ProjectListItem]:
    """The newest first."""
    page = await desk.page(query)
    return listed(page, await ProjectViews(desk).list_items(page.items))


@router.post(
    "/projects",
    name="projects_create_project",
    status_code=status.HTTP_201_CREATED,
    **OPTIONS,
)
async def create_project(
    payload: ProjectCreate, desk: CreateDesk, request: Request, response: Response
) -> ProjectRead:
    """In planning, from a signed contract the caller sees, which has one project at most
    (`409 projects.contract_has_project`), or without a contract, with a name of its own.
    Its analytic account is made with it."""
    project = await ProjectService(desk).create(payload)
    set_location(request, response, "projects_get_project", project_id=project.id)
    return await ProjectViews(desk).read(project)


@router.get(ITEM, name="projects_get_project", response_model_exclude_unset=True)
async def get_project(project_id: uuid.UUID, desk: ViewDesk) -> ProjectRead:
    return await ProjectViews(desk).read(await desk.to_read(project_id))


@router.patch(ITEM, name="projects_update_project", **OPTIONS)
async def update_project(
    project_id: uuid.UUID, payload: ProjectUpdate, desk: UpdateDesk
) -> ProjectRead:
    project = await ProjectService(desk).update(project_id, payload)
    return await ProjectViews(desk).read(project)


@router.delete(
    ITEM,
    name="projects_delete_project",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_project(project_id: uuid.UUID, desk: DeleteDesk) -> None:
    """One in planning, without documents. `409 projects.project_kept` otherwise."""
    await ProjectService(desk).delete(project_id)
