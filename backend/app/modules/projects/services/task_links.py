"""Whom a task is given to, and what it depends on (D-136)."""

import uuid
from collections.abc import Collection

from app.modules.projects.events import TASK_ASSIGNED, TaskAssigned
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import (
    Project,
    ProjectMember,
    ProjectTask,
    TaskAssignee,
    TaskDependency,
)
from app.modules.projects.repositories.planning import Links, waits
from app.modules.projects.services.checks import invalid
from app.modules.projects.services.task_access import TaskDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.outbox import emit


class TaskLinks:
    def __init__(self, tasks: TaskDesk) -> None:
        self.tasks = tasks
        self.session = tasks.session
        self.organization_id = tasks.organization_id
        self.assignees = RecordRepository(self.session, TaskAssignee, self.organization_id)
        self.dependencies = RecordRepository(self.session, TaskDependency, self.organization_id)

    async def give(
        self, project: Project, task: ProjectTask, wanted: Collection[uuid.UUID]
    ) -> bool:
        """To these members of the project and nobody else. Those new to it are told."""
        now = await self.assignees.all(TaskAssignee.task_id == task.id)
        new = set(wanted) - {each.employee_id for each in now}
        members = await self.tasks.desk.members.all(
            ProjectMember.project_id == project.id, ProjectMember.employee_id.in_(new)
        )
        if len(members) != len(new):
            raise invalid("assignee_ids")
        gone = [each for each in now if each.employee_id not in wanted]
        for each in gone:
            await self.session.delete(each)
        for employee_id in dict.fromkeys(each for each in wanted if each in new):
            self.session.add(
                TaskAssignee(
                    id=uuid.uuid7(),
                    organization_id=self.organization_id,
                    task_id=task.id,
                    employee_id=employee_id,
                )
            )
            await emit(
                self.session,
                TASK_ASSIGNED,
                TaskAssigned(
                    task_id=task.id,
                    employee_id=employee_id,
                    assigned_by_id=self.tasks.desk.user_id,
                ),
                aggregate_id=task.id,
                organization_id=self.organization_id,
            )
        return bool(gone or new)

    async def depend(
        self, project: Project, task: ProjectTask, wanted: Collection[uuid.UUID]
    ) -> bool:
        """On these tasks of the project and no others, never in a loop."""
        now = await self.dependencies.all(TaskDependency.task_id == task.id)
        new = set(wanted) - {each.depends_on_id for each in now}
        others = await self.tasks.tasks.all(
            ProjectTask.project_id == project.id, ProjectTask.id.in_(new)
        )
        if len(others) != len(new) or task.id in new:
            raise invalid("depends_on_ids")
        if new and _reaches(await waits(self.session, project), new, task.id):
            raise project_error(ProjectError.TASK_LOOP)
        gone = [each for each in now if each.depends_on_id not in wanted]
        for each in gone:
            await self.session.delete(each)
        for depends_on_id in dict.fromkeys(each for each in wanted if each in new):
            self.session.add(
                TaskDependency(
                    id=uuid.uuid7(),
                    organization_id=self.organization_id,
                    task_id=task.id,
                    depends_on_id=depends_on_id,
                )
            )
        return bool(gone or new)


def _reaches(links: Links, starts: Collection[uuid.UUID], target: uuid.UUID) -> bool:
    """Whether one of `starts` waits for the target, directly or through others."""
    seen: set[uuid.UUID] = set()
    waiting = list(starts)
    while waiting:
        task_id = waiting.pop()
        if task_id == target:
            return True
        if task_id not in seen:
            seen.add(task_id)
            waiting += links.get(task_id, ())
    return False
