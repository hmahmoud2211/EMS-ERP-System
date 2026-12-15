"""Approvals in progress and done: `/workflow-instances`. The list is for oversight (D-089); one
approval is also for the people in it (D-096)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.database import DbSession
from app.modules.approvals.repositories.specs import INSTANCE_SPEC
from app.modules.approvals.routers.common import TAGS, CanViewRequests, Involved
from app.modules.approvals.schemas.instances import InstanceRead, InstanceSummary
from app.modules.approvals.services.instances import InstanceService
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/workflow-instances", tags=TAGS)
list_query = ListQueryDependency(INSTANCE_SPEC)


@router.get("", name="approvals_list_instances", openapi_extra=list_query.openapi_extra)
async def list_instances(
    session: DbSession,
    access: CanViewRequests,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[InstanceSummary]:
    """Newest first. A narrow grant lists the requests of the people in its reach."""
    service = InstanceService(session, access.organization_id, get_registry(request.app))
    return listed(*await service.page(access, query))


@router.get("/{instance_id}", name="approvals_get_instance")
async def get_instance(
    instance_id: uuid.UUID, session: DbSession, member: Involved, request: Request
) -> InstanceRead:
    """With every task and the full history of actions: for its requester, its preparer, and its
    approvers, and for whoever `approvals.requests.view` covers it."""
    service = InstanceService(session, member.organization_id, get_registry(request.app))
    return await service.get(member, instance_id)
