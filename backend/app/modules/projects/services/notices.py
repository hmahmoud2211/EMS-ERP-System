"""What the module tells whom (D-091, D-135): whoever somebody else makes a project's manager, or
adds to one. A notice that is out of date by the time it is dispatched tells nobody."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import employee_account
from app.modules.projects.events import (
    MEMBER_ADDED,
    PROJECT_ASSIGNED,
    TASK_ASSIGNED,
    MemberAdded,
    ProjectAssigned,
    TaskAssigned,
)
from app.modules.projects.models import (
    PROJECT,
    PROJECT_TASK,
    Project,
    ProjectMember,
    ProjectTask,
    TaskAssignee,
)
from app.shared.repositories.records import RecordRepository
from app.shared.services.notification_types import NotificationMessage, NotificationType
from app.shared.services.outbox import Event

_LINK: Final = "/projects/{id}"


def _tell(user_id: uuid.UUID, project: Project) -> NotificationMessage:
    return NotificationMessage(
        recipient_user_ids=frozenset({user_id}),
        entity_type=PROJECT,
        entity_id=project.id,
        params={"name": f"{project.number} · {project.name}"},
    )


async def assigned(
    session: AsyncSession, event: Event[ProjectAssigned]
) -> NotificationMessage | None:
    if event.organization_id is None:
        return None
    projects = RecordRepository(session, Project, event.organization_id)
    project = await projects.get(event.payload.project_id)
    if project is None or project.manager_user_id != event.payload.user_id:
        return None
    return _tell(project.manager_user_id, project)


async def added(session: AsyncSession, event: Event[MemberAdded]) -> NotificationMessage | None:
    """Nobody without an account, and nobody who added themselves."""
    organization_id, payload = event.organization_id, event.payload
    if organization_id is None:
        return None
    project = await RecordRepository(session, Project, organization_id).get(payload.project_id)
    still_member = await RecordRepository(session, ProjectMember, organization_id).any(
        ProjectMember.project_id == payload.project_id,
        ProjectMember.employee_id == payload.employee_id,
    )
    user_id = await employee_account(session, organization_id, payload.employee_id)
    if project is None or not still_member or user_id in {None, payload.added_by_id}:
        return None
    return None if user_id is None else _tell(user_id, project)


async def task_given(
    session: AsyncSession, event: Event[TaskAssigned]
) -> NotificationMessage | None:
    """Unless it was taken back since, or they took it themselves."""
    organization_id, payload = event.organization_id, event.payload
    if organization_id is None:
        return None
    task = await RecordRepository(session, ProjectTask, organization_id).get(payload.task_id)
    still_theirs = await RecordRepository(session, TaskAssignee, organization_id).any(
        TaskAssignee.task_id == payload.task_id, TaskAssignee.employee_id == payload.employee_id
    )
    user_id = await employee_account(session, organization_id, payload.employee_id)
    if task is None or not still_theirs or user_id is None or user_id == payload.assigned_by_id:
        return None
    return NotificationMessage(
        recipient_user_ids=frozenset({user_id}),
        entity_type=PROJECT_TASK,
        entity_id=task.id,
        params={"name": task.title},
    )


NOTIFICATION_TYPES: Final = (
    NotificationType("projects.project_assigned", PROJECT_ASSIGNED, assigned, _LINK),
    NotificationType("projects.member_added", MEMBER_ADDED, added, _LINK),
    NotificationType("projects.task_assigned", TASK_ASSIGNED, task_given, "/projects/tasks/{id}"),
)
