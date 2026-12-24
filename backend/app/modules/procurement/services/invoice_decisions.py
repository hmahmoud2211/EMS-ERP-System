"""What becomes of a supplier's invoice (D-171): an exception is accepted or refused by somebody who
had no part in it or in its order (SoD-05), and one that was entered by mistake is cancelled."""

import uuid
from datetime import UTC, datetime

from app.modules.procurement.enums import INVOICE as MACHINE
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import SupplierInvoice
from app.modules.procurement.schemas.invoices import SupplierInvoiceCancel
from app.modules.procurement.services.invoice_desk import InvoiceDesk
from app.modules.procurement.services.received import settle_bills
from app.modules.procurement.services.spreading import undo
from app.shared.schemas.second_person import ApproveRequest, RejectRequest


async def decide(
    desk: InvoiceDesk, invoice_id: uuid.UUID, payload: ApproveRequest | RejectRequest
) -> SupplierInvoice:
    invoice, order = await desk.to_change(invoice_id, payload.version)
    action = "approve" if isinstance(payload, ApproveRequest) else "reject"
    status = MACHINE.target(action, invoice.status)
    if await desk.is_involved(invoice):
        raise procurement_error(ProcurementError.INVOLVED)
    invoice.status, invoice.decision_note = status, payload.note
    invoice.decided_by_id, invoice.decided_at = desk.user_id, datetime.now(UTC)
    await desk.session.flush()
    if order is not None:
        await settle_bills(desk.orders, order)
    return await desk.committed(invoice)


async def cancel(
    desk: InvoiceDesk, invoice_id: uuid.UUID, payload: SupplierInvoiceCancel
) -> SupplierInvoice:
    """Its number may be entered again. Charges that were spread are taken back."""
    invoice, order = await desk.to_change(invoice_id, payload.version)
    invoice.status = MACHINE.target("cancel", invoice.status)
    invoice.cancelled_at, invoice.cancel_reason = datetime.now(UTC), payload.reason
    landed = await desk.landed_cost_of(invoice_id)
    if landed is not None:
        await undo(desk, landed)
    await desk.session.flush()
    if order is not None:
        await settle_bills(desk.orders, order)
    return await desk.committed(invoice)
