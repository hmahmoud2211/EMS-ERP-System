"""Standing delegations: `/approval-delegations` (D-089)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.modules.approvals.repositories.specs import DELEGATION_SPEC
from app.modules.approvals.routers.common import CONFLICT_RESPONSES, TAGS, CanAct
from app.modules.approvals.schemas.delegations import DelegationCreate, DelegationRead
from app.modules.approvals.services.delegations import DelegationService
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/approval-delegations", tags=TAGS)
list_query = ListQueryDependency(DELEGATION_SPEC)


@router.get("", name="approvals_list_delegations", openapi_extra=list_query.openapi_extra)
async def list_delegations(
    session: DbSession,
    access: CanAct,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[DelegationRead]:
    """The caller's, given or received; every one of the organization's with
    `approvals.delegations.manage`."""
    page = await DelegationService(session, access, get_registry(request.app)).page(query)
    return ListResponse[DelegationRead].from_page(page, DelegationRead)


@router.post(
    "",
    name="approvals_create_delegation",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_delegation(
    payload: DelegationCreate, session: DbSession, access: CanAct, request: Request
) -> DelegationRead:
    """Delegates the caller's tasks, or, with `approvals.delegations.manage`, someone else's."""
    service = DelegationService(session, access, get_registry(request.app))
    return DelegationRead.model_validate(await service.create(payload))


@router.post(
    "/{delegation_id}/actions/revoke",
    name="approvals_revoke_delegation",
    responses=CONFLICT_RESPONSES,
)
async def revoke_delegation(
    delegation_id: uuid.UUID, session: DbSession, access: CanAct, request: Request
) -> DelegationRead:
    service = DelegationService(session, access, get_registry(request.app))
    return DelegationRead.model_validate(await service.revoke(delegation_id))
