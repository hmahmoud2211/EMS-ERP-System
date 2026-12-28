"""Planning tasks and subtasks (D-136): adding, changing, and deleting them."""

import uuid

from app.modules.projects import permissions
from app.modules.projects.enums import FINISHED, ProjectTaskStatus
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import Project, ProjectTask, TaskDependency, WbsElement
from app.modules.projects.models.planning import MAX_TASKS
from app.modules.projects.repositories.planning import last_task
from app.modules.projects.schemas.tasks import ProjectTaskCreate, ProjectTaskUpdate
from app.modules.projects.services.access import check_not_over
from app.modules.projects.services.checks import check_plan, invalid
from app.modules.projects.services.task_access import TaskDesk, touch
from app.modules.projects.services.task_links import TaskLinks
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import apply, merged

_LINKS = frozenset({"assignee_ids", "depends_on_ids"})


class TaskService:
    def __init__(self, tasks: TaskDesk) -> None:
        self.desk = tasks
        self.session = tasks.session
        self.links = TaskLinks(tasks)

    async def add(self, project_id: uuid.UUID, payload: ProjectTaskCreate) -> ProjectTask:
        project = await self.desk.desk.to_change(project_id, permissions.TASKS_MANAGE)
        check_not_over(project)
        count, highest = await last_task(self.session, project)
        if count >= MAX_TASKS:
            raise project_error(ProjectError.PLAN_FULL)
        check_plan(payload.starts_on, payload.due_on)
        await self._check_place(project, payload.parent_id, payload.element_id)
        task = ProjectTask(
            id=uuid.uuid7(),
            organization_id=self.desk.organization_id,
            project_id=project.id,
            task_no=highest + 1,
            status=ProjectTaskStatus.TODO,
            **payload.model_dump(exclude=set(_LINKS)),
        )
        self.session.add(task)
        await self.session.flush()
        await self.links.give(project, task, payload.assignee_ids)
        await self.links.depend(project, task, payload.depends_on_ids)
        return await self._committed(task)

    async def update(self, task_id: uuid.UUID, payload: ProjectTaskUpdate) -> ProjectTask:
        project, task = await self.desk.to_manage(task_id, payload.version)
        if task.status in FINISHED:
            raise project_error(ProjectError.TASK_FINISHED)
        changes = payload.changes()
        check_plan(*merged(task, changes, "starts_on", "due_on").values())
        if changes.get("element_id") is not None:
            await self._check_place(project, task.parent_id, changes["element_id"])
        apply(task, {name: value for name, value in changes.items() if name not in _LINKS})
        linked = False
        if "assignee_ids" in changes:
            linked |= await self.links.give(project, task, changes["assignee_ids"])
        if "depends_on_ids" in changes:
            if task.status != ProjectTaskStatus.TODO:
                await self._check_waits_for_nothing_new(task, changes["depends_on_ids"])
            linked |= await self.links.depend(project, task, changes["depends_on_ids"])
        if linked:
            touch(task)
        return await self._committed(task)

    async def delete(self, task_id: uuid.UUID) -> None:
        """One that nobody started, without subtasks, and that no other depends on."""
        _, task = await self.desk.to_manage(task_id)
        if (
            task.status != ProjectTaskStatus.TODO
            or await self.desk.tasks.any(ProjectTask.parent_id == task.id)
            or await self.links.dependencies.any(TaskDependency.depends_on_id == task.id)
        ):
            raise project_error(ProjectError.TASK_KEPT)
        await self.session.delete(task)
        await self.session.commit()

    async def _check_place(
        self, project: Project, parent_id: uuid.UUID | None, element_id: uuid.UUID | None
    ) -> None:
        if element_id is not None:
            elements = RecordRepository(self.session, WbsElement, self.desk.organization_id)
            known = await elements.any(
                WbsElement.id == element_id, WbsElement.project_id == project.id
            )
            if parent_id is not None or not known:
                raise invalid("element_id")
        if parent_id is not None:
            parent = await self.desk.tasks.one(
                ProjectTask.id == parent_id, ProjectTask.project_id == project.id
            )
            if parent is None or parent.parent_id is not None:
                raise invalid("parent_id")
            if parent.status in FINISHED:
                raise project_error(ProjectError.TASK_FINISHED)

    async def _check_waits_for_nothing_new(
        self, task: ProjectTask, wanted: list[uuid.UUID]
    ) -> None:
        """One that was started can't come to wait for unfinished work."""
        now = await self.links.dependencies.all(TaskDependency.task_id == task.id)
        new = set(wanted) - {each.depends_on_id for each in now}
        if await self.desk.tasks.any(ProjectTask.id.in_(new), ProjectTask.status.not_in(FINISHED)):
            raise project_error(ProjectError.TASK_WAITS)

    async def _committed(self, task: ProjectTask) -> ProjectTask:
        await self.session.commit()
        await self.session.refresh(task)
        return task
