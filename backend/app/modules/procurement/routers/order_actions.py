"""What becomes of a purchase order: `/purchase-orders/{purchase_order_id}/actions` (D-169)."""

import uuid

from fastapi import APIRouter

from app.modules.procurement.routers.common import CONFLICT_RESPONSES, TAGS, ManageOrders
from app.modules.procurement.schemas.orders import (
    PurchaseOrderCancel,
    PurchaseOrderClose,
    PurchaseOrderRead,
    PurchaseOrderRevise,
    PurchaseOrderSend,
    PurchaseOrderSubmit,
    PurchaseOrderWithdraw,
)
from app.modules.procurement.services.order_approval import OrderApprovals
from app.modules.procurement.services.order_views import order_read
from app.modules.procurement.services.orders import PurchaseOrders

router = APIRouter(
    prefix="/purchase-orders/{purchase_order_id}/actions",
    tags=TAGS,
    responses=CONFLICT_RESPONSES,
)


@router.post("/submit", name="procurement_submit_purchase_order")
async def submit_order(
    purchase_order_id: uuid.UUID, payload: PurchaseOrderSubmit, desk: ManageOrders
) -> PurchaseOrderRead:
    """For approval by somebody else than who made it (SoD-05). Its supplier is on the approved
    list (`409 procurement.supplier_not_approved`)."""
    return await order_read(desk, await OrderApprovals(desk).submit(purchase_order_id, payload))


@router.post("/withdraw", name="procurement_withdraw_purchase_order")
async def withdraw_order(
    purchase_order_id: uuid.UUID, payload: PurchaseOrderWithdraw, desk: ManageOrders
) -> PurchaseOrderRead:
    """Once returned, or in review where its workflow allows it: a draft again."""
    return await order_read(desk, await OrderApprovals(desk).withdraw(purchase_order_id, payload))


@router.post("/send", name="procurement_send_purchase_order")
async def send_order(
    purchase_order_id: uuid.UUID, payload: PurchaseOrderSend, desk: ManageOrders
) -> PurchaseOrderRead:
    """Says that the supplier has it. The system transmits nothing to them."""
    return await order_read(desk, await PurchaseOrders(desk).send(purchase_order_id, payload))


@router.post("/revise", name="procurement_revise_purchase_order")
async def revise_order(
    purchase_order_id: uuid.UUID, payload: PurchaseOrderRevise, desk: ManageOrders
) -> PurchaseOrderRead:
    """Opens an approved, sent, or rejected one for changes, to be approved anew. What it was is
    kept."""
    return await order_read(desk, await PurchaseOrders(desk).revise(purchase_order_id, payload))


@router.post("/close", name="procurement_close_purchase_order")
async def close_order(
    purchase_order_id: uuid.UUID, payload: PurchaseOrderClose, desk: ManageOrders
) -> PurchaseOrderRead:
    """One that came in part, when no more of it is expected. The rest isn't committed any more, and
    may be ordered again."""
    return await order_read(desk, await PurchaseOrders(desk).close(purchase_order_id, payload))


@router.post("/cancel", name="procurement_cancel_purchase_order")
async def cancel_order(
    purchase_order_id: uuid.UUID, payload: PurchaseOrderCancel, desk: ManageOrders
) -> PurchaseOrderRead:
    """Before anything is received. It commits to nothing any more."""
    return await order_read(desk, await PurchaseOrders(desk).cancel(purchase_order_id, payload))
