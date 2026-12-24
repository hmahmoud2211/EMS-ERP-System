"""Receipts, issues, transfers, and returns of stock (D-162).

Each is recorded whole or not at all, needs an `Idempotency-Key`, and never changes afterwards: a
mistake is put right by another one. Costs are left out without `inventory.valuation.view`.
"""

import uuid
from typing import Annotated, Any, Final

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.idempotency import require_idempotency_key
from app.modules.inventory.permissions import NEGATIVE_STOCK_FLAG
from app.modules.inventory.repositories.stock_specs import OPERATION_SPEC
from app.modules.inventory.routers.common import CONFLICT_RESPONSES, TAGS, CanMoveStock, CanView
from app.modules.inventory.schemas.operations import (
    StockIssueCreate,
    StockOperationListItem,
    StockOperationRead,
    StockReceiptCreate,
    StockReturnCreate,
    StockTransferCreate,
)
from app.modules.inventory.services.move_views import OperationViews
from app.modules.inventory.services.operations import StockOperations
from app.modules.inventory.services.returns import StockReturns
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse
from app.shared.services.configuration import get_configuration
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(OPERATION_SPEC)
RECORDS: Final[dict[str, Any]] = {
    "status_code": status.HTTP_201_CREATED,
    "dependencies": [Depends(require_idempotency_key)],
    "response_model_exclude_unset": True,
    "responses": CONFLICT_RESPONSES,
}


@router.get(
    "/stock-operations",
    name="inventory_list_stock_operations",
    openapi_extra=list_query.openapi_extra,
)
async def list_stock_operations(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[StockOperationListItem]:
    """The newest first: those from or to a warehouse that the caller's grant reaches."""
    return await OperationViews(session, access).page(query)


@router.get(
    "/stock-operations/{operation_id}",
    name="inventory_get_stock_operation",
    response_model_exclude_unset=True,
)
async def get_stock_operation(
    operation_id: uuid.UUID, session: DbSession, access: CanView
) -> StockOperationRead:
    return await OperationViews(session, access).get(operation_id)


@router.post("/stock-receipts", name="inventory_create_stock_receipt", **RECORDS)
async def create_stock_receipt(
    payload: StockReceiptCreate,
    session: DbSession,
    access: CanMoveStock,
    request: Request,
    response: Response,
) -> StockOperationRead:
    """Stock that came in without a purchase order. A line that states a cost needs
    `inventory.valuation.view`; without one, the product comes in at its average cost, or
    `409 inventory.cost_unknown` when it has none yet."""
    operation = await StockOperations(session, access).receive(payload)
    set_location(request, response, "inventory_get_stock_operation", operation_id=operation.id)
    return await OperationViews(session, access).read(operation)


@router.post("/stock-issues", name="inventory_create_stock_issue", **RECORDS)
async def create_stock_issue(
    payload: StockIssueCreate,
    session: DbSession,
    access: CanMoveStock,
    request: Request,
    response: Response,
) -> StockOperationRead:
    """Stock taken out to be used, at its average cost. `409 insufficient_stock` when a bin has
    less that isn't reserved. A line that names a reservation takes from it."""
    current = await get_configuration(request).for_organization(session, access.organization_id)
    operation = await StockOperations(session, access).issue(
        payload, below_zero=current.flag(NEGATIVE_STOCK_FLAG.key)
    )
    set_location(request, response, "inventory_get_stock_operation", operation_id=operation.id)
    return await OperationViews(session, access).read(operation)


@router.post("/stock-transfers", name="inventory_create_stock_transfer", **RECORDS)
async def create_stock_transfer(
    payload: StockTransferCreate,
    session: DbSession,
    access: CanMoveStock,
    request: Request,
    response: Response,
) -> StockOperationRead:
    """From bin to bin, in one step. The caller's grant reaches both warehouses."""
    operation = await StockOperations(session, access).transfer(payload)
    set_location(request, response, "inventory_get_stock_operation", operation_id=operation.id)
    return await OperationViews(session, access).read(operation)


@router.post("/stock-returns", name="inventory_create_stock_return", **RECORDS)
async def create_stock_return(
    payload: StockReturnCreate,
    session: DbSession,
    access: CanMoveStock,
    request: Request,
    response: Response,
) -> StockOperationRead:
    """What an issue took, coming back at what it was issued for. `409
    inventory.return_exceeds_issue` when more would come back than is still out."""
    operation = await StockReturns(session, access).give_back(payload)
    set_location(request, response, "inventory_get_stock_operation", operation_id=operation.id)
    return await OperationViews(session, access).read(operation)
