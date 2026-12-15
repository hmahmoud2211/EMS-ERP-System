"""Approval tasks: the inbox, and every decision (`/approval-tasks`, API_CONVENTIONS §2, D-089).

Decisions are made only here, never through a module's own "approve" route. Each one takes an
`Idempotency-Key`, so a retry never decides twice.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.database import DbSession
from app.modules.approvals.enums import ActionType
from app.modules.approvals.repositories.specs import TASK_SPEC
from app.modules.approvals.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanAct,
    CanManageWorkflows,
)
from app.modules.approvals.schemas.instances import (
    DecisionRequest,
    HandOverRequest,
    PendingCount,
    ReasonRequest,
    TaskListItem,
    TaskRead,
)
from app.modules.approvals.services.tasks import TaskService
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/approval-tasks", tags=TAGS)
list_query = ListQueryDependency(TASK_SPEC)
Query = Annotated[ListQuery, Depends(list_query)]


@router.get("", name="approvals_list_tasks", openapi_extra=list_query.openapi_extra)
async def list_tasks(
    session: DbSession, access: CanAct, request: Request, query: Query
) -> ListResponse[TaskListItem]:
    """The caller's tasks and those delegated to them now, across every request type. The inbox
    is `?status=pending`. Tasks of the caller's own requests are never listed."""
    service = TaskService(session, access, get_registry(request.app))
    return listed(*await service.inbox(query))


@router.get(
    "/unassigned", name="approvals_list_unassigned_tasks", openapi_extra=list_query.openapi_extra
)
async def list_unassigned_tasks(
    session: DbSession, access: CanManageWorkflows, request: Request, query: Query
) -> ListResponse[TaskListItem]:
    """Pending tasks whose step found nobody to approve them, for an administrator to assign."""
    service = TaskService(session, access, get_registry(request.app))
    return listed(*await service.unassigned(query))


@router.get("/pending-count", name="approvals_count_pending_tasks")
async def count_pending_tasks(session: DbSession, access: CanAct, request: Request) -> PendingCount:
    """How many tasks wait for the caller, for the badge on the app's Requests tab."""
    service = TaskService(session, access, get_registry(request.app))
    return PendingCount(pending=await service.pending())


@router.get("/{task_id}", name="approvals_get_task")
async def get_task(
    task_id: uuid.UUID, session: DbSession, access: CanAct, request: Request
) -> TaskRead:
    """With its request and the request's history."""
    return await TaskService(session, access, get_registry(request.app)).get(task_id)


def _service(session: DbSession, access: CanAct, request: Request) -> TaskService:
    return TaskService(session, access, get_registry(request.app))


Service = Annotated[TaskService, Depends(_service)]


@router.post(
    "/{task_id}/actions/approve", name="approvals_approve_task", responses=CONFLICT_RESPONSES
)
async def approve_task(task_id: uuid.UUID, payload: DecisionRequest, service: Service) -> TaskRead:
    """`403 self_approval_forbidden` for the requester or the preparer, even as a delegate."""
    return await service.act(task_id, ActionType.APPROVE, payload.comment)


@router.post(
    "/{task_id}/actions/reject", name="approvals_reject_task", responses=CONFLICT_RESPONSES
)
async def reject_task(task_id: uuid.UUID, payload: ReasonRequest, service: Service) -> TaskRead:
    """Ends the review: the request is rejected."""
    return await service.act(task_id, ActionType.REJECT, payload.comment)


@router.post(
    "/{task_id}/actions/return", name="approvals_return_task", responses=CONFLICT_RESPONSES
)
async def return_task(task_id: uuid.UUID, payload: ReasonRequest, service: Service) -> TaskRead:
    """Sends the request back to its requester for changes; resubmitting starts the review over."""
    return await service.act(task_id, ActionType.RETURN, payload.comment)


@router.post(
    "/{task_id}/actions/delegate", name="approvals_delegate_task", responses=CONFLICT_RESPONSES
)
async def delegate_task(task_id: uuid.UUID, payload: HandOverRequest, service: Service) -> TaskRead:
    """Passes the task to another eligible approver (`422 approvals.ineligible_approver`)."""
    return await service.act(task_id, ActionType.DELEGATE, payload.comment, payload.user_id)


@router.post(
    "/{task_id}/actions/comment", name="approvals_comment_task", responses=CONFLICT_RESPONSES
)
async def comment_task(task_id: uuid.UUID, payload: ReasonRequest, service: Service) -> TaskRead:
    return await service.act(task_id, ActionType.COMMENT, payload.comment)


@router.post(
    "/{task_id}/actions/reassign", name="approvals_reassign_task", responses=CONFLICT_RESPONSES
)
async def reassign_task(
    task_id: uuid.UUID,
    payload: HandOverRequest,
    session: DbSession,
    access: CanManageWorkflows,
    request: Request,
) -> TaskRead:
    """An administrator assigns a pending task, including one nobody could be given."""
    service = TaskService(session, access, get_registry(request.app))
    return await service.reassign(task_id, payload.user_id, payload.comment)
