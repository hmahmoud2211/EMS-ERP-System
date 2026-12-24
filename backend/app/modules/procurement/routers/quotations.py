"""What suppliers quote: `/supplier-quotations` (D-168). Confidential: read with
`procurement.prices.view`, and written down by whoever asks for quotations."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.modules.procurement.repositories.specs import QUOTATION_SPEC
from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    ManageRfqs,
    QuotedPrices,
)
from app.modules.procurement.schemas.quotations import (
    SupplierQuotationCreate,
    SupplierQuotationListItem,
    SupplierQuotationRead,
    SupplierQuotationUpdate,
)
from app.modules.procurement.services.quotation_views import quotation_items, quotation_read
from app.modules.procurement.services.quotations import SupplierQuotations
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found

router = APIRouter(prefix="/supplier-quotations", tags=TAGS)
list_query = ListQueryDependency(QUOTATION_SPEC)
ITEM = "/{quotation_id}"


@router.get("", name="procurement_list_supplier_quotations", openapi_extra=list_query.openapi_extra)
async def list_quotations(
    desk: QuotedPrices, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[SupplierQuotationListItem]:
    """`supplier_id` is what a supplier has quoted so far."""
    page = await desk.quotations.page(query)
    return listed(page, await quotation_items(desk, page.items))


@router.post(
    "",
    name="procurement_create_supplier_quotation",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_quotation(
    payload: SupplierQuotationCreate, desk: ManageRfqs, request: Request, response: Response
) -> SupplierQuotationRead:
    """From a supplier that was asked, while the request for quotation is sent
    (`409 procurement.rfq_locked`)."""
    created = await SupplierQuotations(desk).create(payload)
    set_location(request, response, "procurement_get_supplier_quotation", quotation_id=created.id)
    return await quotation_read(desk, created)


@router.get(ITEM, name="procurement_get_supplier_quotation")
async def get_quotation(quotation_id: uuid.UUID, desk: QuotedPrices) -> SupplierQuotationRead:
    return await quotation_read(desk, found(await desk.quotations.get(quotation_id)))


@router.patch(ITEM, name="procurement_update_supplier_quotation", responses=CONFLICT_RESPONSES)
async def update_quotation(
    quotation_id: uuid.UUID, payload: SupplierQuotationUpdate, desk: ManageRfqs
) -> SupplierQuotationRead:
    """Until one is selected."""
    return await quotation_read(desk, await SupplierQuotations(desk).update(quotation_id, payload))


@router.delete(
    ITEM,
    name="procurement_delete_supplier_quotation",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_quotation(quotation_id: uuid.UUID, desk: ManageRfqs) -> None:
    """One written down by mistake, or taken back by the supplier."""
    await SupplierQuotations(desk).delete(quotation_id)
