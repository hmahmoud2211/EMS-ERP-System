"""Who sees, manages, and works on which tasks (D-136). A task is as visible as its project.
`projects.tasks.manage` over the project changes it, and whoever it is given to moves it on."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import ColumnElement, select

from app.core.exceptions import AppError, ErrorCode
from app.modules.employees.interface import employees_with_account
from app.modules.projects import permissions
from app.modules.projects.models import Project, ProjectTask, TaskAssignee
from app.modules.projects.services.access import ProjectDesk, check_not_over
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class TaskDesk:
    """The caller's tasks. Changes wait for each other on the project's row."""

    def __init__(self, desk: ProjectDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.organization_id = desk.organization_id
        self.tasks = RecordRepository(desk.session, ProjectTask, desk.organization_id)

    async def page(self, query: ListQuery, *, mine: bool = False) -> Page[ProjectTask]:
        conditions = [await self._visible()]
        if mine:
            conditions.append(self._given_to_caller())
        return await paginate(self.session, self.tasks.scoped(*conditions), query)

    async def to_read(self, task_id: uuid.UUID) -> ProjectTask:
        return found(await self.tasks.one(ProjectTask.id == task_id, await self._visible()))

    async def to_manage(
        self, task_id: uuid.UUID, version: int | None = None
    ) -> tuple[Project, ProjectTask]:
        task = await self.to_read(task_id)
        project = await self.desk.to_change(task.project_id, permissions.TASKS_MANAGE)
        check_not_over(project)
        return project, await self._locked(task_id, version)

    async def to_work_on(self, task_id: uuid.UUID, version: int) -> tuple[Project, ProjectTask]:
        task = await self.to_read(task_id)
        project = found(await self.desk.projects.get(task.project_id, lock=True))
        if not await self.may_work_on(task):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        check_not_over(project)
        return project, await self._locked(task_id, version)

    async def may_manage(self, task: ProjectTask) -> bool:
        return await self.desk.may(permissions.TASKS_MANAGE, task.project_id)

    async def may_work_on(self, task: ProjectTask) -> bool:
        given = await self.tasks.any(ProjectTask.id == task.id, self._given_to_caller())
        return given or await self.may_manage(task)

    async def _locked(self, task_id: uuid.UUID, version: int | None) -> ProjectTask:
        task = found(await self.tasks.get(task_id, lock=True))
        if version is not None:
            ensure_version(task.version, version)
        return task

    async def _visible(self) -> ColumnElement[bool]:
        projects = select(Project.id).where(
            Project.organization_id == self.organization_id,
            await self.desk.reached(permissions.VIEW),
        )
        return ProjectTask.project_id.in_(projects)

    def _given_to_caller(self) -> ColumnElement[bool]:
        given = select(TaskAssignee.task_id).where(
            TaskAssignee.organization_id == self.organization_id,
            TaskAssignee.employee_id.in_(
                employees_with_account(self.organization_id, self.desk.user_id)
            ),
        )
        return ProjectTask.id.in_(given)


def touch(task: ProjectTask) -> None:
    """A change to whom it is given to or what it depends on moves the task's version on."""
    task.updated_at = datetime.now(UTC)
