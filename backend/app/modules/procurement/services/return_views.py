"""Builds the read models of purchase returns, with a fixed number of queries for a page (D-170)."""

from collections.abc import Collection

from app.modules.inventory.interface import named_warehouses
from app.modules.procurement.enums import ReturnReason
from app.modules.procurement.models import PurchaseReturn, PurchaseReturnLine
from app.modules.procurement.schemas.receipts import (
    PurchaseReturnLineRead,
    PurchaseReturnListItem,
    PurchaseReturnRead,
    ReturnedReceipt,
)
from app.modules.procurement.services.receipt_desk import ReceiptDesk
from app.modules.procurement.services.receipt_views import goods_read, orders_read
from app.modules.users.interface import user_summaries


async def return_items(
    desk: ReceiptDesk, returns: Collection[PurchaseReturn]
) -> list[PurchaseReturnListItem]:
    receipts = await desk.receipts.among({each.goods_receipt_id for each in returns})
    of_orders = await orders_read(desk, {each.purchase_order_id for each in receipts.values()})
    return [
        PurchaseReturnListItem(
            id=each.id,
            number=each.number,
            goods_receipt=ReturnedReceipt.model_validate(receipts[each.goods_receipt_id]),
            **of_orders[receipts[each.goods_receipt_id].purchase_order_id],
            returned_on=each.returned_on,
            reason=ReturnReason(each.reason),
            created_at=each.created_at,
        )
        for each in returns
    ]


async def return_read(desk: ReceiptDesk, record: PurchaseReturn) -> PurchaseReturnRead:
    [item] = await return_items(desk, [record])
    lines = await desk.returned.all(
        PurchaseReturnLine.purchase_return_id == record.id,
        order_by=(PurchaseReturnLine.position,),
    )
    came = await desk.lines_of(record.goods_receipt_id)
    goods = await goods_read(desk, item.purchase_order.id, came, lines)
    people = await user_summaries(desk.session, {record.returned_by_id})
    warehouses = await named_warehouses(
        desk.session, desk.organization_id, {record.warehouse_id} if record.warehouse_id else set()
    )
    return PurchaseReturnRead(
        **dict(item),
        returned_by=people.get(record.returned_by_id),
        note=record.note,
        warehouse=warehouses.get(record.warehouse_id) if record.warehouse_id else None,
        quality_inspection_id=record.quality_inspection_id,
        stock_operation_id=record.stock_operation_id,
        lines=[
            PurchaseReturnLineRead(
                **goods[line.id],
                receipt_line_id=line.goods_receipt_line_id,
                lot_number=came[line.goods_receipt_line_id].lot_number,
            )
            for line in lines
        ],
    )
