"""Tasks: `/project-tasks`, over every project the caller sees, and `/projects/{id}/tasks` to add
one (D-136)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.projects.repositories.specs import TASK_SPEC
from app.modules.projects.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    TAGS,
    TASK,
    PlanDesk,
    ViewDesk,
)
from app.modules.projects.schemas.tasks import (
    ProjectTaskCreate,
    ProjectTaskListItem,
    ProjectTaskRead,
    ProjectTaskUpdate,
)
from app.modules.projects.services.task_access import TaskDesk
from app.modules.projects.services.task_views import TaskViews
from app.modules.projects.services.tasks import TaskService
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(TASK_SPEC)
Query = Annotated[ListQuery, Depends(list_query)]


@router.get("/project-tasks", name="projects_list_tasks", openapi_extra=list_query.openapi_extra)
async def list_tasks(desk: ViewDesk, query: Query) -> ListResponse[ProjectTaskListItem]:
    """The first due first. `project_id` keeps those of one project."""
    tasks = TaskDesk(desk)
    page = await tasks.page(query)
    return listed(page, await TaskViews(tasks).list_items(page.items))


@router.get(
    "/project-tasks/mine", name="projects_list_my_tasks", openapi_extra=list_query.openapi_extra
)
async def list_my_tasks(desk: ViewDesk, query: Query) -> ListResponse[ProjectTaskListItem]:
    """Those given to the caller."""
    tasks = TaskDesk(desk)
    page = await tasks.page(query, mine=True)
    return listed(page, await TaskViews(tasks).list_items(page.items))


@router.post(
    f"{ITEM}/tasks",
    name="projects_create_task",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_task(
    project_id: uuid.UUID,
    payload: ProjectTaskCreate,
    desk: PlanDesk,
    request: Request,
    response: Response,
) -> ProjectTaskRead:
    """Members it is given to are told. Tasks never wait for each other
    (`409 projects.task_loop`)."""
    tasks = TaskDesk(desk)
    task = await TaskService(tasks).add(project_id, payload)
    set_location(request, response, "projects_get_task", task_id=task.id)
    return await TaskViews(tasks).read(task)


@router.get(TASK, name="projects_get_task")
async def get_task(task_id: uuid.UUID, desk: ViewDesk) -> ProjectTaskRead:
    tasks = TaskDesk(desk)
    return await TaskViews(tasks).read(await tasks.to_read(task_id))


@router.patch(TASK, name="projects_update_task", responses=CONFLICT_RESPONSES)
async def update_task(
    task_id: uuid.UUID, payload: ProjectTaskUpdate, desk: PlanDesk
) -> ProjectTaskRead:
    tasks = TaskDesk(desk)
    return await TaskViews(tasks).read(await TaskService(tasks).update(task_id, payload))


@router.delete(
    TASK,
    name="projects_delete_task",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_task(task_id: uuid.UUID, desk: PlanDesk) -> None:
    """One that nobody started, without subtasks, and that no other depends on:
    `409 projects.task_kept` otherwise."""
    await TaskService(TaskDesk(desk)).delete(task_id)
