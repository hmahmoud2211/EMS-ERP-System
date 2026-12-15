"""Handing a pending task to someone else (D-089), by one of three actions:

- `delegate`: its assignee, or their delegate, passes it on;
- `reassign`: a workflow administrator assigns it, including a task nobody could be given;
- `escalate`: the escalation job gives an overdue task to the assignee's line manager.

The new assignee must be eligible (`Router.eligible`) and must not already hold a pending task of
the request: one person never settles two of its open steps. The previous assignee is kept in
`delegated_from_user_id`.
"""

import uuid
from datetime import timedelta

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals.enums import ActionType, TaskStatus
from app.modules.approvals.exceptions import ApprovalsError, approvals_error
from app.modules.approvals.models import WorkflowInstance, WorkflowStep, WorkflowTask
from app.modules.approvals.services.engine import Engine


async def hand_over(
    engine: Engine,
    instance: WorkflowInstance,
    tasks: list[WorkflowTask],
    task: WorkflowTask,
    *,
    target: uuid.UUID,
    action: ActionType,
    actor: uuid.UUID | None,
    on_behalf_of: uuid.UUID | None = None,
    comment: str | None = None,
    step: WorkflowStep | None = None,
) -> None:
    """`step` is needed for an escalation: the task's new deadline follows its SLA."""
    if task.status != TaskStatus.PENDING:
        raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
    holds_one = any(
        other.status == TaskStatus.PENDING and other.assignee_user_id == target for other in tasks
    )
    if holds_one or not await engine.router.eligible(instance, [target]):
        detail = field_detail(
            "user_id",
            FieldErrorCode.INVALID_REFERENCE,
            message_key="errors.approvals.ineligible_approver",
        )
        raise approvals_error(ApprovalsError.INELIGIBLE_APPROVER, [detail])
    task.delegated_from_user_id = task.assignee_user_id
    task.assignee_user_id = target
    if action is ActionType.ESCALATE:
        task.escalated_at = engine.now
        if step is not None and step.sla_hours:
            task.due_at = engine.now + timedelta(hours=step.sla_hours)
    engine.record(
        instance,
        action,
        actor,
        task=task,
        on_behalf_of=on_behalf_of,
        target=target,
        comment=comment,
    )
    await engine.announce(instance, task, target)
