"""How a task moves on (D-136). It starts once the project is active and what it depends on is
finished, and is done once its subtasks are. Cancelling is for whoever plans the project."""

import uuid

from sqlalchemy import select

from app.modules.projects.enums import FINISHED, ProjectStatus, ProjectTaskStatus
from app.modules.projects.enums import TASK as MACHINE
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import ProjectTask, TaskDependency
from app.modules.projects.schemas.projects import ProjectOnDay
from app.modules.projects.schemas.tasks import ProjectTaskStop
from app.modules.projects.services.checks import day_of
from app.modules.projects.services.task_access import TaskDesk
from app.shared.schemas.base import ActionRequest


class TaskLifecycle:
    def __init__(self, tasks: TaskDesk) -> None:
        self.desk = tasks
        self.session = tasks.session

    async def start(self, task_id: uuid.UUID, payload: ProjectOnDay) -> ProjectTask:
        project, task = await self.desk.to_work_on(task_id, payload.version)
        status = MACHINE.target("start", task.status)
        if project.status != ProjectStatus.ACTIVE:
            raise project_error(ProjectError.PROJECT_NOT_ACTIVE)
        needed = select(TaskDependency.depends_on_id).where(
            TaskDependency.organization_id == self.desk.organization_id,
            TaskDependency.task_id == task.id,
        )
        if await self._unfinished(ProjectTask.id.in_(needed)):
            raise project_error(ProjectError.TASK_WAITS)
        task.started_on = day_of(payload.on)
        return await self._moved(task, status)

    async def block(self, task_id: uuid.UUID, payload: ProjectTaskStop) -> ProjectTask:
        _, task = await self.desk.to_work_on(task_id, payload.version)
        status = MACHINE.target("block", task.status)
        task.status_reason = payload.reason
        return await self._moved(task, status)

    async def unblock(self, task_id: uuid.UUID, payload: ActionRequest) -> ProjectTask:
        _, task = await self.desk.to_work_on(task_id, payload.version)
        status = MACHINE.target("unblock", task.status)
        task.status_reason = None
        return await self._moved(task, status)

    async def complete(self, task_id: uuid.UUID, payload: ProjectOnDay) -> ProjectTask:
        _, task = await self.desk.to_work_on(task_id, payload.version)
        status = MACHINE.target("complete", task.status)
        if await self._unfinished(ProjectTask.parent_id == task.id):
            raise project_error(ProjectError.SUBTASKS_OPEN)
        task.completed_on = day_of(payload.on, task.started_on)
        return await self._moved(task, status)

    async def reopen(self, task_id: uuid.UUID, payload: ActionRequest) -> ProjectTask:
        """A subtask only while its task isn't finished."""
        _, task = await self.desk.to_work_on(task_id, payload.version)
        status = MACHINE.target("reopen", task.status)
        if task.parent_id is not None and await self.desk.tasks.any(
            ProjectTask.id == task.parent_id, ProjectTask.status.in_(FINISHED)
        ):
            raise project_error(ProjectError.TASK_FINISHED)
        task.completed_on = None
        return await self._moved(task, status)

    async def cancel(self, task_id: uuid.UUID, payload: ProjectTaskStop) -> ProjectTask:
        _, task = await self.desk.to_manage(task_id, payload.version)
        status = MACHINE.target("cancel", task.status)
        if await self._unfinished(ProjectTask.parent_id == task.id):
            raise project_error(ProjectError.SUBTASKS_OPEN)
        task.status_reason = payload.reason
        return await self._moved(task, status)

    async def _unfinished(self, condition: object) -> bool:
        return await self.desk.tasks.any(condition, ProjectTask.status.not_in(FINISHED))

    async def _moved(self, task: ProjectTask, status: ProjectTaskStatus) -> ProjectTask:
        task.status = status
        await self.session.commit()
        await self.session.refresh(task)
        return task
