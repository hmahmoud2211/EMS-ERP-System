"""What becomes of purchase orders (D-169, BUSINESS_WORKFLOWS B6): changed until they go for
approval, sent once approved, and revised, cancelled, or closed after. The system transmits nothing
to a supplier: sending one says that they have it."""

import uuid
from datetime import UTC, datetime
from typing import Final

from app.core.exceptions import AppError, ErrorCode
from app.modules.documents.interface import has_documents
from app.modules.procurement.enums import ORDER as MACHINE
from app.modules.procurement.enums import ORDER_APPROVED, ORDER_EDITABLE, PurchaseOrderStatus
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    PURCHASE_ORDER,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseOrderRevision,
)
from app.modules.procurement.repositories.invoices import is_invoiced
from app.modules.procurement.schemas.orders import (
    PurchaseOrderCancel,
    PurchaseOrderClose,
    PurchaseOrderRevise,
    PurchaseOrderSend,
    PurchaseOrderUpdate,
)
from app.modules.procurement.services.order_checks import check_delivery, check_supplier
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.order_lines import OrderLines
from app.shared.services.records import apply

# What still changes once it is approved: nothing that was approved.
_ALWAYS: Final = frozenset({"contact_id", "expected_on", "shipping_method", "tracking_reference"})


class PurchaseOrders:
    def __init__(self, desk: OrderDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.lines = OrderLines(desk)

    async def update(self, order_id: uuid.UUID, payload: PurchaseOrderUpdate) -> PurchaseOrder:
        order = await self.desk.to_change(order_id, payload.version)
        changes = payload.changes()
        changes.pop("lines", None)
        details_only = payload.lines is None and changes.keys() <= _ALWAYS
        approved = order.status in ORDER_APPROVED
        if order.status not in ORDER_EDITABLE and not (approved and details_only):
            raise procurement_error(ProcurementError.ORDER_LOCKED)
        apply(order, changes)
        order.total = order.lines_total + order.delivery_cost
        await check_delivery(self.desk, order, changes)
        if payload.lines is not None:
            # Quantities that move between lines may leave the total as it was.
            order.updated_at = datetime.now(UTC)
            await self.lines.write(order, payload.lines)
        return await self.desk.committed(order)

    async def delete(self, order_id: uuid.UUID) -> None:
        """A draft that was never decided on. Any other is cancelled, so it stays to be seen."""
        order = await self.desk.to_change(order_id)
        if order.status != PurchaseOrderStatus.DRAFT or order.revision_no > 1:
            raise procurement_error(ProcurementError.ORDER_LOCKED)
        organization_id = self.desk.organization_id
        if await has_documents(self.session, organization_id, PURCHASE_ORDER, order_id):
            raise AppError(ErrorCode.RECORD_IN_USE)
        await self.session.delete(order)
        await self.session.commit()

    async def send(self, order_id: uuid.UUID, payload: PurchaseOrderSend) -> PurchaseOrder:
        order = await self.desk.to_change(order_id, payload.version)
        order.status = MACHINE.target("send", order.status)
        await self.desk.check_still_wanted(order)
        await check_supplier(self.desk, order.supplier_id)
        order.sent_at = datetime.now(UTC)
        return await self.desk.committed(order)

    async def revise(self, order_id: uuid.UUID, payload: PurchaseOrderRevise) -> PurchaseOrder:
        """Opens it for changes, to be approved anew. What was approved is kept, and stays
        committed until then."""
        order = await self.desk.to_change(order_id, payload.version)
        status = MACHINE.target("revise", order.status)
        await self._check_unbilled(order_id)
        await self.desk.check_still_wanted(order)
        lines = await self.desk.lines.all(
            PurchaseOrderLine.purchase_order_id == order_id, order_by=(PurchaseOrderLine.id,)
        )
        self.session.add(
            PurchaseOrderRevision(
                id=uuid.uuid7(),
                organization_id=order.organization_id,
                purchase_order_id=order_id,
                revision_no=order.revision_no,
                status=order.status,
                total=order.total,
                lines=[_kept(line) for line in lines],
                reason=payload.reason,
                changed_by_id=self.desk.user_id,
            )
        )
        order.status, order.revision_no = status, order.revision_no + 1
        order.submitted_at = order.sent_at = None
        order.approved_at = order.approved_by_id = None
        return await self.desk.committed(order)

    async def close(self, order_id: uuid.UUID, payload: PurchaseOrderClose) -> PurchaseOrder:
        """Nothing more is expected of what came in part. The rest may be ordered again."""
        order = await self.desk.to_change(order_id, payload.version)
        order.status, order.committed_total = MACHINE.target("close", order.status), None
        order.closed_at, order.close_reason = datetime.now(UTC), payload.reason
        return await self.desk.committed(order)

    async def cancel(self, order_id: uuid.UUID, payload: PurchaseOrderCancel) -> PurchaseOrder:
        """Before anything is received: after that, it is closed. It commits to nothing any more."""
        order = await self.desk.to_change(order_id, payload.version)
        status = MACHINE.target("cancel", order.status)
        if order.status == PurchaseOrderStatus.DRAFT and order.revision_no == 1:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        await self._check_unbilled(order_id)
        order.status, order.committed_total = status, None
        order.cancelled_at, order.cancel_reason = datetime.now(UTC), payload.reason
        return await self.desk.committed(order)

    async def _check_unbilled(self, order_id: uuid.UUID) -> None:
        """An invoice was compared with the order as it is."""
        if await is_invoiced(self.session, self.desk.organization_id, order_id):
            raise procurement_error(ProcurementError.ALREADY_INVOICED)


def _kept(line: PurchaseOrderLine) -> dict[str, str]:
    return {
        "request_line_id": str(line.purchase_request_line_id),
        "quantity": f"{line.quantity:f}",
        "unit_price": f"{line.unit_price:f}",
    }
