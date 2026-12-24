"""Purchase requests: `/purchase-requests` (D-167)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.modules.procurement import permissions
from app.modules.procurement.repositories.specs import REQUEST_SPEC
from app.modules.procurement.routers.common import CONFLICT_RESPONSES, TAGS, CanView
from app.modules.procurement.schemas.requests import (
    PurchaseRequestCancel,
    PurchaseRequestCreate,
    PurchaseRequestListItem,
    PurchaseRequestRead,
    PurchaseRequestSubmit,
    PurchaseRequestUpdate,
    PurchaseRequestWithdraw,
)
from app.modules.procurement.services.request_approval import RequestApprovals
from app.modules.procurement.services.request_desk import RequestDesk
from app.modules.procurement.services.request_views import request_items, request_read
from app.modules.procurement.services.requests import PurchaseRequests
from app.shared.http import set_location
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/purchase-requests", tags=TAGS)
list_query = ListQueryDependency(REQUEST_SPEC)
ITEM = "/{request_id}"

_CanAsk = Annotated[AccessContext, Depends(require_permission(permissions.REQUESTS_CREATE))]
_IsMember = Annotated[Member, Depends(require_membership(permissions.MODULE_ID))]


def _view(session: DbSession, access: CanView, request: Request) -> RequestDesk:
    return RequestDesk(session, get_registry(request.app), access)


def _ask(session: DbSession, access: _CanAsk, request: Request) -> RequestDesk:
    return RequestDesk(session, get_registry(request.app), access)


def _read(session: DbSession, member: _IsMember, request: Request) -> RequestDesk:
    return RequestDesk(session, get_registry(request.app), member)


ViewDesk = Annotated[RequestDesk, Depends(_view)]
AskDesk = Annotated[RequestDesk, Depends(_ask)]
# Approvers read a request without `procurement.view`: its own rules decide.
ReadDesk = Annotated[RequestDesk, Depends(_read)]


@router.get("", name="procurement_list_purchase_requests", openapi_extra=list_query.openapi_extra)
async def list_requests(
    desk: ViewDesk, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[PurchaseRequestListItem]:
    """Those that the caller's grant reaches: through who asked, the department, or the
    warehouse."""
    page = await desk.page(query)
    return listed(page, await request_items(desk, page.items))


@router.post("", name="procurement_create_purchase_request", status_code=status.HTTP_201_CREATED)
async def create_request(
    payload: PurchaseRequestCreate, desk: AskDesk, request: Request, response: Response
) -> PurchaseRequestRead:
    """A draft. It asks for nothing until it is sent for approval."""
    created = await PurchaseRequests(desk).create(payload)
    set_location(request, response, "procurement_get_purchase_request", request_id=created.id)
    return await request_read(desk, created)


@router.get(ITEM, name="procurement_get_purchase_request")
async def get_request(request_id: uuid.UUID, desk: ReadDesk) -> PurchaseRequestRead:
    """Also for its approvers, while they decide."""
    return await request_read(desk, found(await desk.seen(request_id)))


@router.patch(ITEM, name="procurement_update_purchase_request", responses=CONFLICT_RESPONSES)
async def update_request(
    request_id: uuid.UUID, payload: PurchaseRequestUpdate, desk: AskDesk
) -> PurchaseRequestRead:
    """While it is a draft or returned (`409 procurement.request_locked`)."""
    return await request_read(desk, await PurchaseRequests(desk).update(request_id, payload))


@router.delete(
    ITEM,
    name="procurement_delete_purchase_request",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_request(request_id: uuid.UUID, desk: AskDesk) -> None:
    """A draft."""
    await PurchaseRequests(desk).delete(request_id)


@router.post(
    f"{ITEM}/actions/submit",
    name="procurement_submit_purchase_request",
    responses=CONFLICT_RESPONSES,
)
async def submit_request(
    request_id: uuid.UUID, payload: PurchaseRequestSubmit, desk: AskDesk
) -> PurchaseRequestRead:
    """`409 procurement.approval_unavailable` while the organization has no request type, with a
    published workflow, for purchase requests."""
    return await request_read(desk, await RequestApprovals(desk).submit(request_id, payload))


@router.post(
    f"{ITEM}/actions/withdraw",
    name="procurement_withdraw_purchase_request",
    responses=CONFLICT_RESPONSES,
)
async def withdraw_request(
    request_id: uuid.UUID, payload: PurchaseRequestWithdraw, desk: AskDesk
) -> PurchaseRequestRead:
    """Once returned, or in review where its workflow allows it: a draft again."""
    return await request_read(desk, await RequestApprovals(desk).withdraw(request_id, payload))


@router.post(
    f"{ITEM}/actions/cancel",
    name="procurement_cancel_purchase_request",
    responses=CONFLICT_RESPONSES,
)
async def cancel_request(
    request_id: uuid.UUID, payload: PurchaseRequestCancel, desk: AskDesk
) -> PurchaseRequestRead:
    """An approved one that isn't needed any more."""
    return await request_read(desk, await PurchaseRequests(desk).cancel(request_id, payload))
