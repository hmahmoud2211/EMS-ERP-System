"""The types of projects: `/project-categories` (D-135). Whoever sees projects reads the list."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.projects.repositories.specs import CATEGORY_SPEC
from app.modules.projects.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageCategories,
    CanView,
)
from app.modules.projects.schemas.categories import (
    ProjectCategoryCreate,
    ProjectCategoryRead,
    ProjectCategoryUpdate,
)
from app.modules.projects.services.categories import ProjectCategoryService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/project-categories", tags=TAGS)
list_query = ListQueryDependency(CATEGORY_SPEC)
ITEM = "/{category_id}"


@router.get("", name="projects_list_project_categories", openapi_extra=list_query.openapi_extra)
async def list_categories(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[ProjectCategoryRead]:
    page = await ProjectCategoryService(session, access).page(query)
    return ListResponse[ProjectCategoryRead].from_page(page, ProjectCategoryRead)


@router.post(
    "",
    name="projects_create_project_category",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_category(
    payload: ProjectCategoryCreate,
    session: DbSession,
    access: CanManageCategories,
    request: Request,
    response: Response,
) -> ProjectCategoryRead:
    record = await ProjectCategoryService(session, access).create(payload)
    set_location(request, response, "projects_get_project_category", category_id=record.id)
    return ProjectCategoryRead.model_validate(record)


@router.get(ITEM, name="projects_get_project_category")
async def get_category(
    category_id: uuid.UUID, session: DbSession, access: CanView
) -> ProjectCategoryRead:
    return ProjectCategoryRead.model_validate(
        await ProjectCategoryService(session, access).get(category_id)
    )


@router.patch(ITEM, name="projects_update_project_category", responses=CONFLICT_RESPONSES)
async def update_category(
    category_id: uuid.UUID,
    payload: ProjectCategoryUpdate,
    session: DbSession,
    access: CanManageCategories,
) -> ProjectCategoryRead:
    """A new name shows on every project of it."""
    record = await ProjectCategoryService(session, access).update(category_id, payload)
    return ProjectCategoryRead.model_validate(record)


@router.delete(
    ITEM,
    name="projects_delete_project_category",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_category(
    category_id: uuid.UUID, session: DbSession, access: CanManageCategories
) -> None:
    """One that nothing refers to: `409 record_in_use` otherwise."""
    await ProjectCategoryService(session, access).delete(category_id)


@router.post(
    f"{ITEM}/actions/activate",
    name="projects_activate_project_category",
    responses=CONFLICT_RESPONSES,
)
async def activate_category(
    category_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageCategories,
) -> ProjectCategoryRead:
    record = await ProjectCategoryService(session, access).activate(category_id, payload.version)
    return ProjectCategoryRead.model_validate(record)


@router.post(
    f"{ITEM}/actions/deactivate",
    name="projects_deactivate_project_category",
    responses=CONFLICT_RESPONSES,
)
async def deactivate_category(
    category_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanManageCategories,
) -> ProjectCategoryRead:
    """It can't be newly chosen, and stays on the projects of it."""
    record = await ProjectCategoryService(session, access).deactivate(category_id, payload.version)
    return ProjectCategoryRead.model_validate(record)
