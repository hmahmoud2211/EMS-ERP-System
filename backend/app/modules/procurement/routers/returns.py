"""Goods that go back to their supplier: `/purchase-returns` (D-170). None changes afterwards."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.idempotency import require_idempotency_key
from app.modules.procurement.repositories.specs import RETURN_SPEC
from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    ReceiveGoods,
    ViewReceipts,
)
from app.modules.procurement.schemas.receipts import (
    PurchaseReturnCreate,
    PurchaseReturnListItem,
    PurchaseReturnRead,
)
from app.modules.procurement.services.return_views import return_items, return_read
from app.modules.procurement.services.sending_back import PurchaseReturns
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/purchase-returns", tags=TAGS)
list_query = ListQueryDependency(RETURN_SPEC)


@router.get("", name="procurement_list_purchase_returns", openapi_extra=list_query.openapi_extra)
async def list_returns(
    desk: ViewReceipts, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[PurchaseReturnListItem]:
    """Of the receipts that the caller's grant reaches."""
    page = await desk.page_of_returns(query)
    return listed(page, await return_items(desk, page.items))


@router.post(
    "",
    name="procurement_create_purchase_return",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_idempotency_key)],
    responses=CONFLICT_RESPONSES,
)
async def create_return(
    payload: PurchaseReturnCreate, desk: ReceiveGoods, request: Request, response: Response
) -> PurchaseReturnRead:
    """What was in stock leaves it at once, and the order expects the goods again unless it is
    closed. Also how a receipt that was written down wrongly is put right."""
    record = await PurchaseReturns(desk).create(payload)
    set_location(request, response, "procurement_get_purchase_return", purchase_return_id=record.id)
    return await return_read(desk, record)


@router.get("/{purchase_return_id}", name="procurement_get_purchase_return")
async def get_return(purchase_return_id: uuid.UUID, desk: ViewReceipts) -> PurchaseReturnRead:
    return await return_read(desk, found(await desk.seen_return(purchase_return_id)))
