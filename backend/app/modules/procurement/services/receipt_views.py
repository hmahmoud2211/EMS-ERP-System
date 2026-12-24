"""Builds the read models of goods receipts, with a fixed number of queries for
a page (D-170)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Mapping
from decimal import Decimal
from typing import Any

from app.modules.inventory.interface import named_places, named_units, named_warehouses
from app.modules.procurement.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseReturn,
    PurchaseReturnLine,
    QualityInspection,
    QualityInspectionLine,
)
from app.modules.procurement.repositories.invoices import landed_on
from app.modules.procurement.schemas.receipts import (
    GoodsReceiptLineRead,
    GoodsReceiptListItem,
    GoodsReceiptRead,
    QualityInspectionLineRead,
    QualityInspectionRead,
    ReceivedOrder,
)
from app.modules.procurement.schemas.suppliers import SupplierSummary
from app.modules.procurement.services.receipt_desk import ReceiptDesk
from app.modules.procurement.services.received import ordered_lines
from app.modules.users.interface import user_summaries
from app.shared.services.records import found


async def receipt_items(
    desk: ReceiptDesk, receipts: Collection[GoodsReceipt]
) -> list[GoodsReceiptListItem]:
    of_orders = await orders_read(desk, {each.purchase_order_id for each in receipts})
    warehouses = await named_warehouses(
        desk.session,
        desk.organization_id,
        {each.warehouse_id for each in receipts if each.warehouse_id},
    )
    return [
        GoodsReceiptListItem(
            id=each.id,
            number=each.number,
            **of_orders[each.purchase_order_id],
            warehouse=warehouses.get(each.warehouse_id) if each.warehouse_id else None,
            received_on=each.received_on,
            delivery_note=each.delivery_note,
            created_at=each.created_at,
        )
        for each in receipts
    ]


async def receipt_read(desk: ReceiptDesk, receipt: GoodsReceipt) -> GoodsReceiptRead:
    [item] = await receipt_items(desk, [receipt])
    prices = await desk.orders.sees_prices()
    lines = await desk.lines_of(receipt.id)
    goods = await goods_read(desk, receipt.purchase_order_id, lines, lines.values())
    people = await user_summaries(desk.session, {receipt.received_by_id})
    landed = await landed_on(desk.session, desk.organization_id, lines)
    return GoodsReceiptRead(
        **dict(item),
        received_by=people.get(receipt.received_by_id),
        note=receipt.note,
        stock_operation_id=receipt.stock_operation_id,
        lines=[
            GoodsReceiptLineRead(
                **goods[line.id],
                order_line_id=line.purchase_order_line_id,
                lot_number=line.lot_number,
                accepted_quantity=line.accepted_quantity,
                rejected_quantity=line.rejected_quantity,
                returned_quantity=line.returned_quantity,
                unit_cost=line.unit_cost if prices else None,
                landed_cost=landed.get(line.id, Decimal(0)) if prices else None,
            )
            for line in lines.values()
        ],
        inspections=await _inspections(desk, receipt.id),
        can_view_prices=prices,
    )


async def orders_read(
    desk: ReceiptDesk, order_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, dict[str, Any]]:
    """Each order, with its supplier."""
    orders = await desk.orders.orders.among(order_ids)
    suppliers = await desk.orders.sourcing.suppliers.among(
        {each.supplier_id for each in orders.values()}
    )
    return {
        each.id: {
            "purchase_order": ReceivedOrder.model_validate(each),
            "supplier": SupplierSummary.model_validate(suppliers[each.supplier_id]),
        }
        for each in orders.values()
    }


async def goods_read(
    desk: ReceiptDesk,
    order_id: uuid.UUID,
    came: Mapping[uuid.UUID, GoodsReceiptLine],
    lines: Collection[GoodsReceiptLine] | Collection[PurchaseReturnLine],
) -> dict[uuid.UUID, dict[str, Any]]:
    """What each line is, how much of it, and in which bin."""
    order = found(await desk.orders.orders.get(order_id))
    ordered = await ordered_lines(desk.orders, order)
    units = await named_units(
        desk.session, desk.organization_id, {each.requested.unit_id for each in ordered.values()}
    )
    places = await named_places(
        desk.session,
        desk.organization_id,
        {each.location_id for each in lines if each.location_id},
    )
    goods = {}
    for line in lines:
        receipt_line = (
            line if isinstance(line, GoodsReceiptLine) else came[line.goods_receipt_line_id]
        )
        of_order = ordered[receipt_line.purchase_order_line_id]
        goods[line.id] = {
            "id": line.id,
            "product": of_order.product,
            "description": of_order.requested.description,
            "unit": units[of_order.requested.unit_id],
            "quantity": line.quantity,
            "location": places.get(line.location_id) if line.location_id else None,
            "serial_numbers": line.serial_numbers,
        }
    return goods


async def _inspections(desk: ReceiptDesk, receipt_id: uuid.UUID) -> list[QualityInspectionRead]:
    """The last one first."""
    inspections = await desk.inspections.all(
        QualityInspection.goods_receipt_id == receipt_id, order_by=(QualityInspection.id.desc(),)
    )
    ids = {each.id for each in inspections}
    lines: dict[uuid.UUID, list[QualityInspectionLineRead]] = defaultdict(list)
    for line in await desk.inspected.all(
        QualityInspectionLine.quality_inspection_id.in_(ids),
        order_by=(QualityInspectionLine.id,),
    ):
        lines[line.quality_inspection_id].append(
            QualityInspectionLineRead(
                receipt_line_id=line.goods_receipt_line_id,
                accepted_quantity=line.accepted_quantity,
                rejected_quantity=line.rejected_quantity,
                finding=line.finding,
            )
        )
    returns = await desk.returns.all(PurchaseReturn.quality_inspection_id.in_(ids))
    returned = {each.quality_inspection_id: each.id for each in returns}
    people = await user_summaries(desk.session, {each.inspected_by_id for each in inspections})
    return [
        QualityInspectionRead(
            id=each.id,
            inspected_on=each.inspected_on,
            inspected_by=people.get(each.inspected_by_id),
            note=each.note,
            purchase_return_id=returned.get(each.id),
            lines=lines[each.id],
            created_at=each.created_at,
        )
        for each in inspections
    ]
