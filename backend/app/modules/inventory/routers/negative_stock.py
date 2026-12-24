"""Exceptions that let stock go below zero: `/negative-stock-exceptions` (D-163). The organization
turns them on with the flag `inventory.negative_stock_exceptions`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.inventory.repositories.control_specs import EXCEPTION_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanApproveNegativeStock,
    CanMoveStock,
    CanView,
)
from app.modules.inventory.schemas.adjustments import (
    NegativeStockExceptionCreate,
    NegativeStockExceptionRead,
)
from app.modules.inventory.schemas.requests import ApproveRequest, RejectRequest
from app.modules.inventory.services.control_views import exception_reads
from app.modules.inventory.services.negative_stock import NegativeStockService, ensure_allowed
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.configuration import ConfigurationDependency, get_configuration
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/negative-stock-exceptions", tags=TAGS)
list_query = ListQueryDependency(EXCEPTION_SPEC)
ITEM = "/{exception_id}"


@router.get(
    "", name="inventory_list_negative_stock_exceptions", openapi_extra=list_query.openapi_extra
)
async def list_exceptions(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[NegativeStockExceptionRead]:
    page = await NegativeStockService(session, access).page(query)
    return listed(page, await exception_reads(session, access.organization_id, page.items))


@router.post(
    "",
    name="inventory_create_negative_stock_exception",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_exception(
    payload: NegativeStockExceptionCreate,
    session: DbSession,
    access: CanMoveStock,
    request: Request,
    response: Response,
) -> NegativeStockExceptionRead:
    """It holds nothing until somebody else approves it. One at a time for a product in a bin."""
    ensure_allowed(
        await get_configuration(request).for_organization(session, access.organization_id)
    )
    record = await NegativeStockService(session, access).create(payload)
    set_location(
        request, response, "inventory_get_negative_stock_exception", exception_id=record.id
    )
    [read] = await exception_reads(session, access.organization_id, [record])
    return read


@router.get(ITEM, name="inventory_get_negative_stock_exception")
async def get_exception(
    exception_id: uuid.UUID, session: DbSession, access: CanView
) -> NegativeStockExceptionRead:
    record = await NegativeStockService(session, access).get(exception_id)
    [read] = await exception_reads(session, access.organization_id, [record])
    return read


@router.post(
    f"{ITEM}/actions/approve",
    name="inventory_approve_negative_stock_exception",
    responses=CONFLICT_RESPONSES,
)
async def approve_exception(
    exception_id: uuid.UUID,
    payload: ApproveRequest,
    session: DbSession,
    access: CanApproveNegativeStock,
    configuration: ConfigurationDependency,
) -> NegativeStockExceptionRead:
    """From now on, issues may take the bin as far below zero as it says."""
    ensure_allowed(await configuration.for_organization(session, access.organization_id))
    record = await NegativeStockService(session, access).approve(exception_id, payload)
    [read] = await exception_reads(session, access.organization_id, [record])
    return read


@router.post(
    f"{ITEM}/actions/reject",
    name="inventory_reject_negative_stock_exception",
    responses=CONFLICT_RESPONSES,
)
async def reject_exception(
    exception_id: uuid.UUID,
    payload: RejectRequest,
    session: DbSession,
    access: CanApproveNegativeStock,
) -> NegativeStockExceptionRead:
    """With a note, for whoever asked for it."""
    record = await NegativeStockService(session, access).reject(exception_id, payload)
    [read] = await exception_reads(session, access.organization_id, [record])
    return read


@router.post(
    f"{ITEM}/actions/cancel",
    name="inventory_cancel_negative_stock_exception",
    responses=CONFLICT_RESPONSES,
)
async def cancel_exception(
    exception_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanMoveStock
) -> NegativeStockExceptionRead:
    """By whoever asked for it, while nobody has decided."""
    record = await NegativeStockService(session, access).cancel(exception_id, payload.version)
    [read] = await exception_reads(session, access.organization_id, [record])
    return read


@router.post(
    f"{ITEM}/actions/close",
    name="inventory_close_negative_stock_exception",
    responses=CONFLICT_RESPONSES,
)
async def close_exception(
    exception_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanApproveNegativeStock,
) -> NegativeStockExceptionRead:
    """Ends an approved one. `409 inventory.still_negative` while the bin is below zero."""
    record = await NegativeStockService(session, access).close(exception_id, payload.version)
    [read] = await exception_reads(session, access.organization_id, [record])
    return read
