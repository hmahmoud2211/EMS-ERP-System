"""Adjustments: `/stock-adjustments` (D-163). Whoever moves stock asks for one, and somebody else
approves it (SoD-08). Costs are left out without `inventory.valuation.view`."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.idempotency import require_idempotency_key
from app.modules.inventory.repositories.control_specs import ADJUSTMENT_SPEC
from app.modules.inventory.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanApproveAdjustments,
    CanMoveStock,
    CanView,
)
from app.modules.inventory.schemas.adjustments import (
    StockAdjustmentCreate,
    StockAdjustmentListItem,
    StockAdjustmentRead,
)
from app.modules.inventory.schemas.requests import ApproveRequest, RejectRequest
from app.modules.inventory.services.adjustment_views import AdjustmentViews
from app.modules.inventory.services.adjustments import AdjustmentService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/stock-adjustments", tags=TAGS)
list_query = ListQueryDependency(ADJUSTMENT_SPEC)
ITEM = "/{adjustment_id}"


@router.get("", name="inventory_list_adjustments", openapi_extra=list_query.openapi_extra)
async def list_adjustments(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[StockAdjustmentListItem]:
    """The newest first. `status=pending` are those that wait for somebody."""
    page = await AdjustmentService(session, access).page(query)
    return listed(page, await AdjustmentViews(session, access).items(page.items))


@router.post(
    "",
    name="inventory_create_adjustment",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_idempotency_key)],
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def create_adjustment(
    payload: StockAdjustmentCreate,
    session: DbSession,
    access: CanMoveStock,
    request: Request,
    response: Response,
) -> StockAdjustmentRead:
    """No stock moves until somebody else approves it. What the ledger couldn't take as it is now
    is refused already."""
    adjustment = await AdjustmentService(session, access).create(payload)
    set_location(request, response, "inventory_get_adjustment", adjustment_id=adjustment.id)
    return await AdjustmentViews(session, access).read(adjustment)


@router.get(ITEM, name="inventory_get_adjustment", response_model_exclude_unset=True)
async def get_adjustment(
    adjustment_id: uuid.UUID, session: DbSession, access: CanView
) -> StockAdjustmentRead:
    adjustment = await AdjustmentService(session, access).get(adjustment_id)
    return await AdjustmentViews(session, access).read(adjustment)


@router.post(
    f"{ITEM}/actions/approve",
    name="inventory_approve_adjustment",
    dependencies=[Depends(require_idempotency_key)],
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def approve_adjustment(
    adjustment_id: uuid.UUID,
    payload: ApproveRequest,
    session: DbSession,
    access: CanApproveAdjustments,
) -> StockAdjustmentRead:
    """Moves the stock. `403 inventory.own_request` for whoever asked for it."""
    record = await AdjustmentService(session, access).approve(adjustment_id, payload)
    return await AdjustmentViews(session, access).read(record)


@router.post(
    f"{ITEM}/actions/reject",
    name="inventory_reject_adjustment",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def reject_adjustment(
    adjustment_id: uuid.UUID,
    payload: RejectRequest,
    session: DbSession,
    access: CanApproveAdjustments,
) -> StockAdjustmentRead:
    """With a note, for whoever asked for it."""
    record = await AdjustmentService(session, access).reject(adjustment_id, payload)
    return await AdjustmentViews(session, access).read(record)


@router.post(
    f"{ITEM}/actions/cancel",
    name="inventory_cancel_adjustment",
    response_model_exclude_unset=True,
    responses=CONFLICT_RESPONSES,
)
async def cancel_adjustment(
    adjustment_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanMoveStock
) -> StockAdjustmentRead:
    """By whoever asked for it, while nobody has decided."""
    record = await AdjustmentService(session, access).cancel(adjustment_id, payload.version)
    return await AdjustmentViews(session, access).read(record)
