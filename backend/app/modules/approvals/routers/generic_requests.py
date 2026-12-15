"""A requester's own generic requests: `/generic-requests` (D-090).

Approvers and overseers see a request with its approval, at `/approval-tasks` and
`/workflow-instances`; here, someone else's request looks missing (`404`).
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.core.database import DbSession
from app.core.permissions import AccessContext
from app.modules.approvals.repositories.specs import GENERIC_REQUEST_SPEC
from app.modules.approvals.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreateRequests,
    listed,
)
from app.modules.approvals.schemas.generic_requests import (
    GenericRequestCancel,
    GenericRequestCreate,
    GenericRequestListItem,
    GenericRequestRead,
    GenericRequestUpdate,
)
from app.modules.approvals.services.generic_requests import GenericRequestService
from app.modules.approvals.services.request_views import RequestViews
from app.shared.registries import get_registry
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/generic-requests", tags=TAGS)
list_query = ListQueryDependency(GENERIC_REQUEST_SPEC)
ITEM = "/{request_id}"


def _service(session: DbSession, access: AccessContext, request: Request) -> GenericRequestService:
    return GenericRequestService(session, access, get_registry(request.app))


@router.get("", name="approvals_list_generic_requests", openapi_extra=list_query.openapi_extra)
async def list_requests(
    session: DbSession,
    access: CanCreateRequests,
    request: Request,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[GenericRequestListItem]:
    """The caller's own requests, newest first."""
    page = await _service(session, access, request).page(query)
    views = RequestViews(session, access.organization_id)
    return listed(page, await views.list_items(page.items))


@router.post(
    "",
    name="approvals_create_generic_request",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_request(
    payload: GenericRequestCreate, session: DbSession, access: CanCreateRequests, request: Request
) -> GenericRequestRead:
    """A draft, under the type's published form. Values may be partial; each one given must fit."""
    record = await _service(session, access, request).create(payload)
    return await RequestViews(session, access.organization_id).read(record)


@router.get(ITEM, name="approvals_get_generic_request")
async def get_request(
    request_id: uuid.UUID, session: DbSession, access: CanCreateRequests, request: Request
) -> GenericRequestRead:
    return await RequestViews(session, access.organization_id).read(
        await _service(session, access, request).get(request_id)
    )


@router.patch(ITEM, name="approvals_update_generic_request", responses=CONFLICT_RESPONSES)
async def update_request(
    request_id: uuid.UUID,
    payload: GenericRequestUpdate,
    session: DbSession,
    access: CanCreateRequests,
    request: Request,
) -> GenericRequestRead:
    """Replaces the values of a draft or a returned request."""
    record = await _service(session, access, request).update(request_id, payload)
    return await RequestViews(session, access.organization_id).read(record)


@router.delete(
    ITEM,
    name="approvals_delete_generic_request",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_request(
    request_id: uuid.UUID, session: DbSession, access: CanCreateRequests, request: Request
) -> None:
    """Only a draft, which was never submitted."""
    await _service(session, access, request).delete(request_id)


@router.post(
    f"{ITEM}/actions/submit", name="approvals_submit_generic_request", responses=CONFLICT_RESPONSES
)
async def submit_request(
    request_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanCreateRequests,
    request: Request,
) -> GenericRequestRead:
    """Checks every value, numbers the request the first time, and sends it for approval. A
    returned request goes back into review under the same workflow version."""
    record = await _service(session, access, request).submit(request_id, payload.version)
    return await RequestViews(session, access.organization_id).read(record)


@router.post(
    f"{ITEM}/actions/cancel", name="approvals_cancel_generic_request", responses=CONFLICT_RESPONSES
)
async def cancel_request(
    request_id: uuid.UUID,
    payload: GenericRequestCancel,
    session: DbSession,
    access: CanCreateRequests,
    request: Request,
) -> GenericRequestRead:
    """Withdraws a returned request, or one in review where its workflow allows it."""
    record = await _service(session, access, request).cancel(request_id, payload)
    return await RequestViews(session, access.organization_id).read(record)
