"""Builds the read models of tasks, with a fixed number of queries per page (D-136)."""

import uuid
from collections.abc import Collection

from app.modules.employees.interface import employee_summaries
from app.modules.projects.enums import FINISHED, OVER, ProjectPriority, ProjectTaskStatus
from app.modules.projects.models import ProjectTask, TaskDependency
from app.modules.projects.repositories.planning import assignees_of, dependencies_of
from app.modules.projects.schemas.tasks import (
    ProjectTaskListItem,
    ProjectTaskRead,
    ProjectTaskSummary,
    TaskProject,
)
from app.modules.projects.services.checks import today
from app.modules.projects.services.task_access import TaskDesk
from app.shared.repositories.records import RecordRepository


class TaskViews:
    def __init__(self, tasks: TaskDesk) -> None:
        self.desk = tasks
        self.session = tasks.session
        self.organization_id = tasks.organization_id

    async def list_items(self, tasks: Collection[ProjectTask]) -> list[ProjectTaskListItem]:
        ids = {each.id for each in tasks}
        projects = await self.desk.desk.projects.among({each.project_id for each in tasks})
        given = await assignees_of(self.session, self.organization_id, ids)
        needed = await dependencies_of(self.session, self.organization_id, ids)
        people = await employee_summaries(
            self.session, self.organization_id, {one for each in given.values() for one in each}
        )
        return [
            ProjectTaskListItem(
                id=task.id,
                task_no=task.task_no,
                title=task.title,
                status=ProjectTaskStatus(task.status),
                project=TaskProject.model_validate(projects[task.project_id]),
                element_id=task.element_id,
                parent_id=task.parent_id,
                priority=ProjectPriority(task.priority),
                starts_on=task.starts_on,
                due_on=task.due_on,
                overdue=_overdue(task),
                planned_hours=task.planned_hours,
                assignees=[people[each] for each in given.get(task.id, ())],
                depends_on_ids=needed.get(task.id, []),
                version=task.version,
                updated_at=task.updated_at,
            )
            for task in tasks
        ]

    async def read(self, task: ProjectTask) -> ProjectTaskRead:
        [item] = await self.list_items([task])
        project = (await self.desk.desk.projects.among({task.project_id}))[task.project_id]
        dependents = await RecordRepository(self.session, TaskDependency, self.organization_id).all(
            TaskDependency.depends_on_id == task.id
        )
        is_open = project.status not in OVER
        return ProjectTaskRead(
            **item.model_dump(),
            description=task.description,
            started_on=task.started_on,
            completed_on=task.completed_on,
            status_reason=task.status_reason,
            depends_on=await self._summaries(item.depends_on_ids),
            needed_by=await self._summaries([each.task_id for each in dependents]),
            subtasks=[
                ProjectTaskSummary.model_validate(each)
                for each in await self.desk.tasks.all(
                    ProjectTask.parent_id == task.id, order_by=(ProjectTask.task_no,)
                )
            ],
            can_manage=is_open and await self.desk.may_manage(task),
            can_work=is_open and await self.desk.may_work_on(task),
            created_at=task.created_at,
        )

    async def _summaries(self, task_ids: Collection[uuid.UUID]) -> list[ProjectTaskSummary]:
        tasks = await self.desk.tasks.among(task_ids)
        in_order = sorted(tasks.values(), key=lambda each: each.task_no)
        return [ProjectTaskSummary.model_validate(each) for each in in_order]


def _overdue(task: ProjectTask) -> bool:
    return task.status not in FINISHED and task.due_on is not None and task.due_on < today()
