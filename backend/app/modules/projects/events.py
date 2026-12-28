"""The module's outbox events (D-087, D-135). Ids only. `services/notices.py` says who is told."""

import uuid
from typing import Final

from pydantic import BaseModel

from app.shared.services.outbox import EventType


class ProjectCreated(BaseModel):
    """From a signed contract (BUSINESS_WORKFLOWS A8), or without one (D-138)."""

    project_id: uuid.UUID
    contract_id: uuid.UUID | None


class ProjectAssigned(BaseModel):
    """Somebody else made this person the project's manager."""

    project_id: uuid.UUID
    user_id: uuid.UUID


class MemberAdded(BaseModel):
    project_id: uuid.UUID
    employee_id: uuid.UUID
    added_by_id: uuid.UUID


class TaskAssigned(BaseModel):
    task_id: uuid.UUID
    employee_id: uuid.UUID
    assigned_by_id: uuid.UUID


PROJECT_CREATED: Final = EventType("projects.project.created", ProjectCreated)
PROJECT_ASSIGNED: Final = EventType("projects.project.assigned", ProjectAssigned)
MEMBER_ADDED: Final = EventType("projects.member.added", MemberAdded)
TASK_ASSIGNED: Final = EventType("projects.task.assigned", TaskAssigned)
EVENT_TYPES: Final = (PROJECT_CREATED, PROJECT_ASSIGNED, MEMBER_ADDED, TASK_ASSIGNED)
