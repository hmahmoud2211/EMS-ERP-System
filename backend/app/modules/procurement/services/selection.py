"""Selecting a supplier's quotation, with who chose it and why (D-168, BUSINESS_WORKFLOWS B5).

It needn't be the lowest: the reason says why. A closed request for quotation may have another one
selected, as when the supplier doesn't keep to its quotation: the audit trail has both. Orders
(D-169) end that: while one stands for its quotation, no other is selected.
"""

import uuid
from datetime import UTC, datetime

from app.modules.procurement.enums import RFQ_MACHINE, RfqStatus
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import RFQ, Rfq, SupplierSelection
from app.modules.procurement.repositories.orders import is_ordered
from app.modules.procurement.schemas.rfqs import RfqSelect
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.rfq_desk import RfqDesk
from app.modules.procurement.services.rfq_suppliers import ensure_usable
from app.shared.services.audit.events import record_event
from app.shared.services.records import found


async def select_quotation(desk: RfqDesk, rfq_id: uuid.UUID, payload: RfqSelect) -> Rfq:
    rfq = await desk.to_change(rfq_id, payload.version)
    if rfq.status != RfqStatus.CLOSED:
        rfq.status = RFQ_MACHINE.target("select", rfq.status)
    await desk.check_still_wanted(rfq)
    if await is_ordered(desk.session, desk.organization_id, rfq_id=rfq_id):
        raise procurement_error(ProcurementError.ALREADY_ORDERED)
    quotation = await desk.quotations.get(payload.quotation_id)
    if quotation is None or quotation.rfq_id != rfq_id:
        raise invalid("quotation_id")
    now = datetime.now(UTC)
    if quotation.valid_until is not None and quotation.valid_until < now.date():
        raise procurement_error(ProcurementError.QUOTATION_EXPIRED)
    # Nobody takes the supplier out of use in the meantime.
    suppliers = await desk.suppliers.among({quotation.supplier_id}, share=True)
    supplier = found(suppliers.get(quotation.supplier_id))
    ensure_usable(supplier)
    selection = await desk.selections.one(SupplierSelection.rfq_id == rfq_id)
    if selection is None:
        selection = SupplierSelection(
            id=uuid.uuid7(), organization_id=desk.organization_id, rfq_id=rfq_id
        )
        desk.session.add(selection)
    selection.quotation_id = quotation.id
    selection.selected_by_id = desk.user_id
    selection.selected_at = rfq.closed_at = now
    selection.reason = payload.reason
    record_event(
        desk.session,
        "procurement.supplier_selected",
        organization_id=desk.organization_id,
        entity_type=RFQ,
        entity_id=rfq_id,
        details={
            "number": rfq.number,
            "supplier_id": supplier.id,
            "supplier_number": supplier.number,
            "quotation_id": quotation.id,
        },
    )
    return await desk.committed(rfq)
