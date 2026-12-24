"""What becomes of a supplier's invoice: `/supplier-invoices/{supplier_invoice_id}/actions`
(D-171)."""

import uuid

from fastapi import APIRouter

from app.modules.procurement.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    DecideInvoices,
    ManageInvoices,
)
from app.modules.procurement.schemas.invoices import (
    ChargesSpread,
    ChargesUndo,
    SupplierInvoiceCancel,
    SupplierInvoiceMatch,
    SupplierInvoiceRead,
)
from app.modules.procurement.services.invoice_decisions import cancel, decide
from app.modules.procurement.services.invoice_views import invoice_read
from app.modules.procurement.services.invoicing import SupplierInvoicing
from app.modules.procurement.services.spreading import spread, undo_spread
from app.shared.schemas.second_person import ApproveRequest, RejectRequest

router = APIRouter(
    prefix="/supplier-invoices/{supplier_invoice_id}/actions",
    tags=TAGS,
    responses=CONFLICT_RESPONSES,
)


@router.post("/match", name="procurement_match_supplier_invoice")
async def match_invoice(
    supplier_invoice_id: uuid.UUID, payload: SupplierInvoiceMatch, desk: ManageInvoices
) -> SupplierInvoiceRead:
    """Compares an exception again, such as once the goods came."""
    invoicing = SupplierInvoicing(desk)
    return await invoice_read(
        desk, await invoicing.match_again(supplier_invoice_id, payload.version)
    )


@router.post("/approve", name="procurement_approve_supplier_invoice")
async def approve_invoice(
    supplier_invoice_id: uuid.UUID, payload: ApproveRequest, desk: DecideInvoices
) -> SupplierInvoiceRead:
    """Accepts an exception as it is. `403 procurement.involved` for whoever entered it, or had a
    part in its order (SoD-05)."""
    return await invoice_read(desk, await decide(desk, supplier_invoice_id, payload))


@router.post("/reject", name="procurement_reject_supplier_invoice")
async def reject_invoice(
    supplier_invoice_id: uuid.UUID, payload: RejectRequest, desk: DecideInvoices
) -> SupplierInvoiceRead:
    """Nothing is owed for it. `403 procurement.involved`, as for approving."""
    return await invoice_read(desk, await decide(desk, supplier_invoice_id, payload))


@router.post("/cancel", name="procurement_cancel_supplier_invoice")
async def cancel_invoice(
    supplier_invoice_id: uuid.UUID, payload: SupplierInvoiceCancel, desk: ManageInvoices
) -> SupplierInvoiceRead:
    """One that was entered by mistake. Its number may be entered again."""
    return await invoice_read(desk, await cancel(desk, supplier_invoice_id, payload))


@router.post("/spread-charges", name="procurement_spread_supplier_invoice_charges")
async def spread_charges(
    supplier_invoice_id: uuid.UUID, payload: ChargesSpread, desk: ManageInvoices
) -> SupplierInvoiceRead:
    """Its freight, customs, and other charges over the goods of receipts, whose stock is worth
    that much more. Of a product that partly left the stock, only the rest takes its share."""
    return await invoice_read(desk, await spread(desk, supplier_invoice_id, payload))


@router.post("/undo-spread", name="procurement_undo_supplier_invoice_spread")
async def undo_charges(
    supplier_invoice_id: uuid.UUID, payload: ChargesUndo, desk: ManageInvoices
) -> SupplierInvoiceRead:
    return await invoice_read(desk, await undo_spread(desk, supplier_invoice_id, payload.version))
