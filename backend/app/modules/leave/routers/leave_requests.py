"""Leave that employees ask for: `/api/v1/leave-requests` (D-107)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.employees.interface import own_record
from app.modules.leave.repositories.requests import LeaveRequestRepository
from app.modules.leave.repositories.specs import REQUEST_SPEC
from app.modules.leave.routers.common import CONFLICT_RESPONSES, TAGS, CanView, Now, Own
from app.modules.leave.schemas.requests import (
    LeaveDocumentsAdd,
    LeavePreview,
    LeavePreviewRequest,
    LeaveRequestCancel,
    LeaveRequestCreate,
    LeaveRequestListItem,
    LeaveRequestRead,
    LeaveRequestResubmit,
)
from app.modules.leave.services.requests import LeaveRequestService
from app.modules.leave.services.views import LeaveViews, preview_of
from app.shared.http import set_location
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.scope import OrgScope

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(REQUEST_SPEC)
REQUESTS = "/leave-requests"
ITEM = f"{REQUESTS}/{{leave_request_id}}"


def _service(session: DbSession, member: Own, now: Now, request: Request) -> LeaveRequestService:
    return LeaveRequestService(session, get_registry(request.app), member, now)


Service = Annotated[LeaveRequestService, Depends(_service)]


async def _listed(
    session: DbSession, scope: OrgScope, query: ListQuery
) -> ListResponse[LeaveRequestListItem]:
    page = await LeaveRequestRepository(session, scope.organization_id).page_in(scope, query)
    return listed(page, await LeaveViews(session, scope.organization_id).items(page.items))


@router.get(REQUESTS, name="leave_list_requests", openapi_extra=list_query.openapi_extra)
async def list_requests(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[LeaveRequestListItem]:
    """Of the employees in reach, what HR entered included. Those one is asked to approve are in
    the approval inbox."""
    return await _listed(session, access.scope, query)


@router.get(
    f"/me{REQUESTS}", name="leave_list_own_requests", openapi_extra=list_query.openapi_extra
)
async def list_own_requests(
    session: DbSession, member: Own, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[LeaveRequestListItem]:
    return await _listed(session, (await own_record(session, member)).scope, query)


@router.post(f"{REQUESTS}/actions/preview", name="leave_preview_request")
async def preview_request(payload: LeavePreviewRequest, service: Service) -> LeavePreview:
    """How many days one's own leave would come to, what it would leave of each balance, and why it
    would be refused, if it would. Nothing is kept."""
    return preview_of(await service.preview(payload))


@router.post(
    REQUESTS,
    name="leave_create_request",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_request(
    payload: LeaveRequestCreate, service: Service, request: Request, response: Response
) -> LeaveRequestRead:
    """Asks for leave of one's own. It goes through the approval engine, and is taken off the
    balance once it is approved. `409` with the reason it can't be, which the preview has too."""
    leave = await service.create(payload)
    set_location(request, response, "leave_get_request", leave_request_id=leave.id)
    return await _read(service, leave.id)


@router.get(ITEM, name="leave_get_request")
async def get_request(leave_request_id: uuid.UUID, service: Service) -> LeaveRequestRead:
    """One's own, of an employee in reach, or one to approve."""
    return await _read(service, leave_request_id)


@router.post(
    f"{ITEM}/actions/resubmit", name="leave_resubmit_request", responses=CONFLICT_RESPONSES
)
async def resubmit_request(
    leave_request_id: uuid.UUID, payload: LeaveRequestResubmit, service: Service
) -> LeaveRequestRead:
    """One that was returned, with what it asks for now."""
    await service.resubmit(leave_request_id, payload)
    return await _read(service, leave_request_id)


@router.post(f"{ITEM}/actions/cancel", name="leave_cancel_request", responses=CONFLICT_RESPONSES)
async def cancel_request(
    leave_request_id: uuid.UUID, payload: LeaveRequestCancel, service: Service
) -> LeaveRequestRead:
    """One's own: before it is decided, as its workflow allows, or once approved, until it begins.
    With `leave.requests.manage`, somebody else's approved leave, with a reason. What it took off
    the balance comes back."""
    await service.cancel(leave_request_id, payload)
    return await _read(service, leave_request_id)


@router.post(
    f"{ITEM}/actions/add-documents", name="leave_add_documents", responses=CONFLICT_RESPONSES
)
async def add_documents(
    leave_request_id: uuid.UUID, payload: LeaveDocumentsAdd, service: Service
) -> LeaveRequestRead:
    """A certificate that came later, while the leave is to be decided or approved. What it already
    has stays."""
    await service.add_documents(leave_request_id, payload)
    return await _read(service, leave_request_id)


async def _read(service: LeaveRequestService, request_id: uuid.UUID) -> LeaveRequestRead:
    leave = await service.get(request_id)
    views = LeaveViews(service.session, service.organization_id)
    return await views.request(leave, service.member)
