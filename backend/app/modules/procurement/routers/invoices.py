"""Suppliers' invoices: `/supplier-invoices`, and how far they may differ (D-171)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.idempotency import require_idempotency_key
from app.modules.procurement.repositories.specs import INVOICE_SPEC
from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanDecideInvoices,
    CanViewInvoices,
    ManageInvoices,
    ViewInvoices,
)
from app.modules.procurement.schemas.invoices import (
    ProcurementSettingsRead,
    ProcurementSettingsUpdate,
    SupplierInvoiceCreate,
    SupplierInvoiceListItem,
    SupplierInvoiceRead,
)
from app.modules.procurement.services.invoice_views import invoice_items, invoice_read
from app.modules.procurement.services.invoicing import SupplierInvoicing
from app.modules.procurement.services.tolerances import read_settings, replace_settings
from app.shared.http import set_location
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency
from app.shared.services.records import found, organization_wide_scope

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(INVOICE_SPEC)
INVOICES = "/supplier-invoices"
SETTINGS = "/procurement-settings"


@router.get(
    INVOICES, name="procurement_list_supplier_invoices", openapi_extra=list_query.openapi_extra
)
async def list_invoices(
    desk: ViewInvoices, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[SupplierInvoiceListItem]:
    page = await desk.invoices.page(query)
    return listed(page, await invoice_items(desk, page.items))


@router.post(
    INVOICES,
    name="procurement_create_supplier_invoice",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_idempotency_key)],
    responses=CONFLICT_RESPONSES,
)
async def create_invoice(
    payload: SupplierInvoiceCreate, desk: ManageInvoices, request: Request, response: Response
) -> SupplierInvoiceRead:
    """It is compared with its order and what came at once: `matched`, or an `exception` that
    somebody else decides on. `409 duplicate_record` for a supplier's number that is entered."""
    invoice = await SupplierInvoicing(desk).create(payload)
    name = "procurement_get_supplier_invoice"
    set_location(request, response, name, supplier_invoice_id=invoice.id)
    return await invoice_read(desk, invoice)


@router.get(f"{INVOICES}/{{supplier_invoice_id}}", name="procurement_get_supplier_invoice")
async def get_invoice(supplier_invoice_id: uuid.UUID, desk: ViewInvoices) -> SupplierInvoiceRead:
    return await invoice_read(desk, found(await desk.invoices.get(supplier_invoice_id)))


@router.get(SETTINGS, name="procurement_get_settings")
async def get_settings(session: DbSession, access: CanViewInvoices) -> ProcurementSettingsRead:
    """Until the organization chooses, nothing may differ."""
    return await read_settings(session, organization_wide_scope(access).organization_id)


@router.put(SETTINGS, name="procurement_update_settings", responses=CONFLICT_RESPONSES)
async def update_settings(
    payload: ProcurementSettingsUpdate, session: DbSession, access: CanDecideInvoices
) -> ProcurementSettingsRead:
    """For invoices that are compared from now on."""
    return await replace_settings(session, access, payload)
