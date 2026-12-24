"""What suppliers ask for their products: `/supplier-prices` (D-166). Confidential: read with
`procurement.prices.view`, and changed by whoever manages suppliers."""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.modules.procurement.repositories.specs import PRICE_SPEC
from app.modules.procurement.routers.common import CONFLICT_RESPONSES, TAGS, ManageDesk, PriceDesk
from app.modules.procurement.schemas.prices import (
    SupplierPriceCreate,
    SupplierPriceRead,
    SupplierPriceUpdate,
)
from app.modules.procurement.services.prices import PriceService
from app.modules.procurement.services.views import ProcurementViews
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/supplier-prices", tags=TAGS)
list_query = ListQueryDependency(PRICE_SPEC, besides=("valid_on",))
ITEM = "/{price_id}"


@router.get("", name="procurement_list_supplier_prices", openapi_extra=list_query.openapi_extra)
async def list_prices(
    desk: PriceDesk,
    query: Annotated[ListQuery, Depends(list_query)],
    valid_on: Annotated[date | None, Query(description="Only those that hold on this day")] = None,
) -> ListResponse[SupplierPriceRead]:
    """`supplier_id` is a supplier's price list, and `product_id` who sells a product."""
    page = await PriceService(desk).page(query, valid_on)
    return listed(page, await ProcurementViews(desk).prices(page.items))


@router.post(
    "",
    name="procurement_create_supplier_price",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_price(
    payload: SupplierPriceCreate, desk: ManageDesk, request: Request, response: Response
) -> SupplierPriceRead:
    """`409 procurement.price_overlaps` when the product has another price of this supplier on some
    of these days, in this currency and from this quantity on."""
    price = await PriceService(desk).create(payload)
    set_location(request, response, "procurement_get_supplier_price", price_id=price.id)
    return await ProcurementViews(desk).price(price)


@router.get(ITEM, name="procurement_get_supplier_price")
async def get_price(price_id: uuid.UUID, desk: PriceDesk) -> SupplierPriceRead:
    return await ProcurementViews(desk).price(await PriceService(desk).get(price_id))


@router.patch(ITEM, name="procurement_update_supplier_price", responses=CONFLICT_RESPONSES)
async def update_price(
    price_id: uuid.UUID, payload: SupplierPriceUpdate, desk: ManageDesk
) -> SupplierPriceRead:
    return await ProcurementViews(desk).price(await PriceService(desk).update(price_id, payload))


@router.delete(
    ITEM, name="procurement_delete_supplier_price", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_price(price_id: uuid.UUID, desk: ManageDesk) -> None:
    """One entered by mistake. End one that held, so it stays to be seen."""
    await PriceService(desk).delete(price_id)
