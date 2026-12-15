"""Approvals in progress and done, for oversight: `/workflow-instances` (D-089)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.database import DbSession
from app.modules.approvals.repositories.specs import INSTANCE_SPEC
from app.modules.approvals.routers.common import TAGS, CanViewRequests, listed
from app.modules.approvals.schemas.instances import InstanceRead, InstanceSummary
from app.modules.approvals.services.instances import InstanceService
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse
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
    service = InstanceService(session, access, get_registry(request.app))
    return listed(*await service.page(query))


@router.get("/{instance_id}", name="approvals_get_instance")
async def get_instance(
    instance_id: uuid.UUID, session: DbSession, access: CanViewRequests, request: Request
) -> InstanceRead:
    """With every task and the full history of actions."""
    return await InstanceService(session, access, get_registry(request.app)).get(instance_id)
