"""The module's outbox events (ARCHITECTURE §6.4, D-087, D-089). Ids only, never record content.

`notifications` (P2-05) tells assignees, their delegates, and requesters from these.
"""

import uuid
from typing import Final

from pydantic import BaseModel

from app.modules.approvals.enums import InstanceStatus
from app.shared.services.outbox import EventType


class TaskAssigned(BaseModel):
    workflow_task_id: uuid.UUID
    workflow_instance_id: uuid.UUID
    assignee_user_id: uuid.UUID


class TaskOverdue(BaseModel):
    workflow_task_id: uuid.UUID
    workflow_instance_id: uuid.UUID
    # None for a task nobody could be assigned: administrators hear of it.
    assignee_user_id: uuid.UUID | None


class InstanceChanged(BaseModel):
    workflow_instance_id: uuid.UUID
    entity_type: str
    entity_id: uuid.UUID
    requester_user_id: uuid.UUID
    status: InstanceStatus


TASK_ASSIGNED: Final = EventType("approvals.task.assigned", TaskAssigned)
TASK_OVERDUE: Final = EventType("approvals.task.overdue", TaskOverdue)
INSTANCE_EVENTS: Final = {
    status: EventType(f"approvals.instance.{status.value}", InstanceChanged)
    for status in (
        InstanceStatus.APPROVED,
        InstanceStatus.REJECTED,
        InstanceStatus.RETURNED,
        InstanceStatus.CANCELLED,
    )
}
EVENT_TYPES: Final = (TASK_ASSIGNED, TASK_OVERDUE, *INSTANCE_EVENTS.values())
