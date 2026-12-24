"""Sending a purchase order for approval, and what its outcome does (D-089, D-169,
BUSINESS_WORKFLOWS B6).

The organization sets up a request type for purchase orders, with its workflow, whose steps may test
the total, what the prices rest on, the supplier, and the department. Neither whoever made the order
nor whoever sends it approves it (SoD-05). The engine approves at once what no step applies to, in
the name of whoever sent it: such an order isn't sent.
"""

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from functools import partial
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.procurement.enums import ORDER as MACHINE
from app.modules.procurement.enums import PriceBasis, PurchaseOrderStatus, SupplierApproval
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import PURCHASE_ORDER, PurchaseOrder, SupplierSelection
from app.modules.procurement.schemas.orders import PurchaseOrderSubmit, PurchaseOrderWithdraw
from app.modules.procurement.services.approval_flow import ACTIONS, ApprovalFlow, SubjectOf
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.order_lines import OrderLines
from app.modules.procurement.services.rfq_suppliers import ensure_usable
from app.shared.repositories.records import RecordRepository
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    ApprovalSubject,
    Fact,
    FactKind,
    Outcome,
)
from app.shared.services.records import found


class OrderApprovals:
    def __init__(self, desk: OrderDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.flow = ApprovalFlow(desk.session, desk.registry, desk.caller, PURCHASE_ORDER)

    async def submit(self, order_id: uuid.UUID, payload: PurchaseOrderSubmit) -> PurchaseOrder:
        order = await self.desk.to_change(order_id, payload.version)
        returned = order.status == PurchaseOrderStatus.RETURNED
        status = MACHINE.target("submit", order.status)
        await self._check_ready(order)
        route = await self.flow.route(order_id, payload.request_type_id, returned=returned)
        order.status, order.submitted_at = status, datetime.now(UTC)
        await self.flow.enter(route, await self._subject(order))
        # Approved already: by nobody but the sender.
        if order.status == PurchaseOrderStatus.APPROVED:
            raise procurement_error(ProcurementError.ORDER_NEEDS_APPROVER)
        return await self.desk.committed(order)

    async def withdraw(self, order_id: uuid.UUID, payload: PurchaseOrderWithdraw) -> PurchaseOrder:
        """Once returned, or in review where its workflow allows it: a draft again."""
        order = await self.desk.to_change(order_id, payload.version)
        MACHINE.target("withdraw", order.status)
        await self.flow.withdraw(order_id, await self._subject(order), payload.comment)
        return await self.desk.committed(order)

    async def _check_ready(self, order: PurchaseOrder) -> None:
        """What it rests on still holds, and its supplier is on the approved list."""
        desk = self.desk
        await desk.check_still_wanted(order)
        suppliers = await desk.sourcing.suppliers.among({order.supplier_id}, share=True)
        supplier = found(suppliers.get(order.supplier_id))
        ensure_usable(supplier)
        if supplier.approval_status != SupplierApproval.APPROVED:
            raise procurement_error(ProcurementError.SUPPLIER_NOT_APPROVED)
        if order.quotation_id is not None and not await desk.sourcing.selections.any(
            SupplierSelection.quotation_id == order.quotation_id
        ):
            raise procurement_error(ProcurementError.QUOTATION_NOT_SELECTED)
        await OrderLines(desk).check_again(order)

    async def _subject(self, order: PurchaseOrder) -> SubjectOf:
        request = found(await self.desk.requests.requests.get(order.purchase_request_id))
        basis = await OrderLines(self.desk).basis(order)
        return partial(order_subject, order, basis, request.department_id, sender=self.desk.user_id)


def order_subject(
    order: PurchaseOrder,
    basis: PriceBasis,
    department_id: uuid.UUID | None,
    requester: uuid.UUID,
    request_type_id: uuid.UUID | None,
    *,
    sender: uuid.UUID,
) -> ApprovalSubject:
    """The order as approvers see it, and as the workflow routes it. The engine leaves out
    its requester and one more: who made it, or else who sends a returned one again."""
    others = [person for person in (order.made_by_id, sender) if person != requester]
    return ApprovalSubject(
        entity_type=PURCHASE_ORDER,
        entity_id=order.id,
        organization_id=order.organization_id,
        requester_user_id=requester,
        reference=order.number,
        prepared_by_user_id=others[0] if others else None,
        amount=order.total,
        currency_code=order.currency_code,
        facts={
            "price_basis": basis.value,
            "revision_no": Decimal(order.revision_no),
            "supplier_id": order.supplier_id,
            "department_id": department_id,
        },
        request_type_id=request_type_id,
    )


async def apply_outcome(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Moves the order to its approval's outcome. `submit` moved it into review."""
    action = ACTIONS.get(outcome.outcome)
    if action is None:
        return
    orders = RecordRepository(session, PurchaseOrder, outcome.organization_id)
    order = await orders.get(outcome.entity_id, lock=True)
    if order is None:
        msg = "An approval outlived its purchase order"
        raise LookupError(msg)
    if outcome.outcome is Outcome.APPROVED:
        # Nobody decided (`submit`): the engine asks no maker to.
        if outcome.actor_user_id in {None, order.made_by_id}:
            raise procurement_error(ProcurementError.ORDER_NEEDS_APPROVER)
        order.approved_at, order.approved_by_id = datetime.now(UTC), outcome.actor_user_id
        order.committed_total = order.total
    elif outcome.outcome is Outcome.CANCELLED:
        order.submitted_at = None
    order.status = MACHINE.target(action, order.status)


APPROVABLE_ORDER: Final = ApprovableType(
    PURCHASE_ORDER,
    hook=apply_outcome,
    facts=(
        Fact("price_basis", FactKind.CHOICE, tuple(PriceBasis)),
        # Above 1: it was approved or rejected before, and has changed.
        Fact("revision_no", FactKind.DECIMAL),
        Fact("supplier_id", FactKind.UUID),
        Fact("department_id", FactKind.UUID),
    ),
    link="/procurement/orders/{id}",
)
