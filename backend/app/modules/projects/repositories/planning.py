"""Queries over a project's plan (D-136)."""

import uuid
from collections import defaultdict
from collections.abc import Collection

from sqlalchemy import Select, exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.projects.enums import FINISHED, ProjectTaskStatus
from app.modules.projects.models import Project, ProjectTask, TaskAssignee, TaskDependency

type Links = dict[uuid.UUID, set[uuid.UUID]]


async def has_unfinished_tasks(
    session: AsyncSession, project: Project, employee_id: uuid.UUID
) -> bool:
    statement = (
        select(TaskAssignee.id)
        .join(ProjectTask, ProjectTask.id == TaskAssignee.task_id)
        .where(
            TaskAssignee.organization_id == project.organization_id,
            TaskAssignee.employee_id == employee_id,
            ProjectTask.project_id == project.id,
            ProjectTask.status.not_in(FINISHED),
        )
    )
    return bool(await session.scalar(select(exists(statement))))


async def waits(session: AsyncSession, project: Project) -> Links:
    """What each task of the project waits for: a task for those it depends on, before it starts,
    and for its subtasks, before it is done."""
    links: Links = defaultdict(set)
    subtasks = select(ProjectTask.parent_id, ProjectTask.id).where(
        ProjectTask.organization_id == project.organization_id,
        ProjectTask.project_id == project.id,
        ProjectTask.parent_id.is_not(None),
    )
    depends = (
        select(TaskDependency.task_id, TaskDependency.depends_on_id)
        .join(ProjectTask, ProjectTask.id == TaskDependency.task_id)
        .where(
            TaskDependency.organization_id == project.organization_id,
            ProjectTask.project_id == project.id,
        )
    )
    for statement in (subtasks, depends):
        for task_id, other_id in await session.execute(statement):
            if task_id is not None:
                links[task_id].add(other_id)
    return links


async def last_task(session: AsyncSession, project: Project) -> tuple[int, int]:
    """How many tasks the project has, and the highest number among them."""
    statement = select(func.count(), func.coalesce(func.max(ProjectTask.task_no), 0)).where(
        ProjectTask.organization_id == project.organization_id,
        ProjectTask.project_id == project.id,
    )
    count, highest = (await session.execute(statement)).one()
    return count, highest


async def tasks_done(
    session: AsyncSession, organization_id: uuid.UUID, project_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, tuple[int, int]]:
    """How many tasks of each project are done, and how many count. A cancelled one doesn't, and
    one with subtasks counts by them."""
    subtask = aliased(ProjectTask)
    split = exists().where(
        subtask.organization_id == organization_id,
        subtask.parent_id == ProjectTask.id,
        subtask.status != ProjectTaskStatus.CANCELLED,
    )
    statement = (
        select(
            ProjectTask.project_id,
            func.count().filter(ProjectTask.status == ProjectTaskStatus.DONE),
            func.count(),
        )
        .where(
            ProjectTask.organization_id == organization_id,
            ProjectTask.project_id.in_(project_ids),
            ProjectTask.status != ProjectTaskStatus.CANCELLED,
            ~split,
        )
        .group_by(ProjectTask.project_id)
    )
    return {
        project_id: (done, counted)
        for project_id, done, counted in await session.execute(statement)
    }


async def assignees_of(
    session: AsyncSession, organization_id: uuid.UUID, task_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[uuid.UUID]]:
    """The employees each task is given to, the first first."""
    statement = (
        select(TaskAssignee.task_id, TaskAssignee.employee_id)
        .where(TaskAssignee.organization_id == organization_id, TaskAssignee.task_id.in_(task_ids))
        .order_by(TaskAssignee.id)
    )
    return await _grouped(session, statement)


async def dependencies_of(
    session: AsyncSession, organization_id: uuid.UUID, task_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, list[uuid.UUID]]:
    statement = (
        select(TaskDependency.task_id, TaskDependency.depends_on_id)
        .where(
            TaskDependency.organization_id == organization_id, TaskDependency.task_id.in_(task_ids)
        )
        .order_by(TaskDependency.id)
    )
    return await _grouped(session, statement)


async def _grouped(
    session: AsyncSession, statement: Select[uuid.UUID, uuid.UUID]
) -> dict[uuid.UUID, list[uuid.UUID]]:
    grouped: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
    for task_id, other_id in await session.execute(statement):
        grouped[task_id].append(other_id)
    return grouped
