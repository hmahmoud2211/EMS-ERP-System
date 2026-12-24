"""Who sees suppliers' invoices and changes them (D-171).

Everything about them is an amount, so it is all for organization-wide grants. A change locks the
order first and then the invoice, so receipts, returns, and invoices of an order wait for each
other.
"""

import uuid
from collections.abc import Sequence

from app.modules.approvals.interface import acted_on
from app.modules.procurement import permissions
from app.modules.procurement.models import (
    PURCHASE_ORDER,
    LandedCost,
    LandedCostLine,
    PurchaseOrder,
    PurchaseOrderRevision,
    SupplierInvoice,
    SupplierInvoiceLine,
)
from app.modules.procurement.services.desk import may
from app.modules.procurement.services.receipt_desk import ReceiptDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class InvoiceDesk:
    def __init__(self, receipts: ReceiptDesk) -> None:
        self.receipts = receipts
        self.orders = receipts.orders
        self.session = receipts.session
        self.organization_id = receipts.organization_id
        self.user_id = receipts.user_id
        session, organization_id = self.session, self.organization_id
        self.invoices = RecordRepository(session, SupplierInvoice, organization_id)
        self.lines = RecordRepository(session, SupplierInvoiceLine, organization_id)
        self.landed = RecordRepository(session, LandedCost, organization_id)
        self.landed_lines = RecordRepository(session, LandedCostLine, organization_id)

    async def may_see(self) -> bool:
        return await may(self.orders.caller, permissions.SUPPLIER_INVOICES_VIEW)

    async def may_manage(self) -> bool:
        return await may(self.orders.caller, permissions.SUPPLIER_INVOICES_MANAGE)

    async def may_decide(self, invoice: SupplierInvoice) -> bool:
        if not await may(self.orders.caller, permissions.MATCH_EXCEPTIONS_APPROVE):
            return False
        return not await self.is_involved(invoice)

    async def is_involved(self, invoice: SupplierInvoice) -> bool:
        """Whether the caller entered it, or made, changed, or decided on its order (SoD-05)."""
        if invoice.entered_by_id == self.user_id:
            return True
        if invoice.purchase_order_id is None:
            return False
        order = found(await self.orders.orders.get(invoice.purchase_order_id))
        if self.user_id in {order.made_by_id, order.approved_by_id}:
            return True
        if await self.orders.revisions.any(
            PurchaseOrderRevision.purchase_order_id == order.id,
            PurchaseOrderRevision.changed_by_id == self.user_id,
        ):
            return True
        acted = await acted_on(self.session, self.organization_id, PURCHASE_ORDER, order.id)
        return self.user_id in acted

    async def lines_of(self, invoice_id: uuid.UUID) -> Sequence[SupplierInvoiceLine]:
        return await self.lines.all(
            SupplierInvoiceLine.supplier_invoice_id == invoice_id,
            order_by=(SupplierInvoiceLine.position,),
        )

    async def landed_cost_of(self, invoice_id: uuid.UUID) -> LandedCost | None:
        return await self.landed.one(
            LandedCost.supplier_invoice_id == invoice_id, LandedCost.undone_at.is_(None)
        )

    async def to_change(
        self, invoice_id: uuid.UUID, version: int
    ) -> tuple[SupplierInvoice, PurchaseOrder | None]:
        """Both locked. The router checked the grant itself."""
        invoice, order = found(await self.invoices.get(invoice_id)), None
        if invoice.purchase_order_id is not None:
            order = await self.orders.to_change(invoice.purchase_order_id)
        return await self.locked(invoice_id, version), order

    async def locked(self, invoice_id: uuid.UUID, version: int) -> SupplierInvoice:
        invoice = found(await self.invoices.get(invoice_id, lock=True))
        ensure_version(invoice.version, version)
        return invoice

    async def committed(self, invoice: SupplierInvoice) -> SupplierInvoice:
        await self.session.commit()
        await self.session.refresh(invoice)
        return invoice
