"""Goods receipts and their inspections: `/goods-receipts` (D-170). None changes afterwards."""

import uuid
from typing import Annotated, Any, Final

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.idempotency import require_idempotency_key
from app.modules.procurement.repositories.specs import RECEIPT_SPEC
from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    InspectGoods,
    ReceiveGoods,
    ViewReceipts,
)
from app.modules.procurement.schemas.receipts import (
    GoodsReceiptCreate,
    GoodsReceiptListItem,
    GoodsReceiptRead,
    QualityInspectionCreate,
)
from app.modules.procurement.services.inspecting import inspect
from app.modules.procurement.services.receipt_views import receipt_items, receipt_read
from app.modules.procurement.services.receiving import GoodsReceiving
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/goods-receipts", tags=TAGS)
list_query = ListQueryDependency(RECEIPT_SPEC)
ITEM = "/{goods_receipt_id}"
RECORDS: Final[dict[str, Any]] = {
    "status_code": status.HTTP_201_CREATED,
    "dependencies": [Depends(require_idempotency_key)],
    "responses": CONFLICT_RESPONSES,
}


@router.get("", name="procurement_list_goods_receipts", openapi_extra=list_query.openapi_extra)
async def list_receipts(
    desk: ViewReceipts, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[GoodsReceiptListItem]:
    """For the orders, and in the warehouses, that the caller's grant reaches."""
    page = await desk.page(query)
    return listed(page, await receipt_items(desk, page.items))


@router.post("", name="procurement_create_goods_receipt", **RECORDS)
async def create_receipt(
    payload: GoodsReceiptCreate, desk: ReceiveGoods, request: Request, response: Response
) -> GoodsReceiptRead:
    """Of an order that the supplier has. What is kept in stock is in it at once. `409
    procurement.exceeds_order` for more than is still expected."""
    receipt = await GoodsReceiving(desk).create(payload)
    set_location(request, response, "procurement_get_goods_receipt", goods_receipt_id=receipt.id)
    return await receipt_read(desk, receipt)


@router.get(ITEM, name="procurement_get_goods_receipt")
async def get_receipt(goods_receipt_id: uuid.UUID, desk: ViewReceipts) -> GoodsReceiptRead:
    return await receipt_read(desk, found(await desk.seen(goods_receipt_id)))


@router.post(f"{ITEM}/inspections", name="procurement_create_quality_inspection", **RECORDS)
async def create_inspection(
    goods_receipt_id: uuid.UUID, payload: QualityInspectionCreate, desk: InspectGoods
) -> GoodsReceiptRead:
    """The receipt with it. What it rejects goes back to the supplier: it leaves the stock at once,
    and a purchase return is made."""
    return await receipt_read(desk, await inspect(desk, goods_receipt_id, payload))
