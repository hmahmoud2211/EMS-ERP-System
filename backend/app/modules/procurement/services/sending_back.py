"""Purchase returns (D-170, BUSINESS_WORKFLOWS B8): goods of a receipt that go back to the supplier,
because an inspection rejected them or for another reason. What was in stock leaves it with the same
transaction, and the order expects the goods again unless it is closed."""

import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.inventory.interface import Goods, PurchasedStock, Source
from app.modules.procurement import permissions
from app.modules.procurement.enums import ReturnReason
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    PURCHASE_RETURN,
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseOrder,
    PurchaseReturn,
    PurchaseReturnLine,
)
from app.modules.procurement.schemas.receipts import PurchaseReturnCreate
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.numbers import next_return_number
from app.modules.procurement.services.receipt_desk import ReceiptDesk, check_day
from app.modules.procurement.services.received import (
    OrderedLine,
    ordered_lines,
    settle,
    stock_problems,
)


@dataclass(frozen=True, slots=True)
class GoingBack:
    # The field of the request, such as `lines.0`, and what the request calls the quantity.
    field: str
    quantity_field: str
    receipt_line_id: uuid.UUID
    quantity: Decimal
    location_id: uuid.UUID | None
    serial_numbers: Sequence[str]


@dataclass(frozen=True, slots=True)
class WhyBack:
    on: date
    reason: ReturnReason
    note: str | None
    warehouse_id: uuid.UUID | None
    inspection_id: uuid.UUID | None = None


class PurchaseReturns:
    def __init__(self, desk: ReceiptDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, payload: PurchaseReturnCreate) -> PurchaseReturn:
        if payload.reason == ReturnReason.REJECTED:
            raise invalid("reason", FieldErrorCode.INVALID_CHOICE)
        check_day("returned_on", payload.returned_on)
        permission = permissions.RECEIPTS_CREATE
        locked = await self.desk.to_change(payload.goods_receipt_id, permission)
        if locked is None:
            raise invalid("goods_receipt_id")
        order, receipt = locked
        if payload.returned_on < receipt.received_on:
            raise invalid("returned_on", FieldErrorCode.OUT_OF_RANGE)
        goods = [
            GoingBack(
                *(f"lines.{index}", "quantity", each.receipt_line_id, each.quantity),
                *(each.location_id, each.serial_numbers),
            )
            for index, each in enumerate(payload.lines)
        ]
        why = WhyBack(payload.returned_on, payload.reason, payload.note, payload.warehouse_id)
        record = await self.send_back(order, receipt, goods, why, permission)
        await self.session.commit()
        return record

    async def send_back(
        self,
        order: PurchaseOrder,
        receipt: GoodsReceipt,
        goods: Sequence[GoingBack],
        why: WhyBack,
        permission: str,
    ) -> PurchaseReturn:
        """In the caller's transaction, with the order locked."""
        desk = self.desk
        lines = await desk.lines_of(receipt.id)
        ordered = await ordered_lines(desk.orders, order)
        _check(goods, lines, ordered)
        record = PurchaseReturn(
            id=uuid.uuid7(),
            organization_id=desk.organization_id,
            goods_receipt_id=receipt.id,
            quality_inspection_id=why.inspection_id,
            returned_on=why.on,
            returned_by_id=desk.user_id,
            reason=why.reason,
            note=why.note,
            warehouse_id=why.warehouse_id or receipt.warehouse_id,
        )
        record.stock_operation_id = await self._out_of_stock(
            record, goods, lines, ordered, permission
        )
        for each in goods:
            line = lines[each.receipt_line_id]
            line.returned_quantity += each.quantity
            ordered[line.purchase_order_line_id].line.received_quantity -= each.quantity
        settle(order, ordered)
        record.number = await next_return_number(self.session, desk.organization_id)
        self.session.add(record)
        await self.session.flush()
        self.session.add_all(
            PurchaseReturnLine(
                id=uuid.uuid7(),
                organization_id=desk.organization_id,
                purchase_return_id=record.id,
                position=position,
                goods_receipt_line_id=each.receipt_line_id,
                quantity=each.quantity,
                location_id=each.location_id,
                serial_numbers=list(each.serial_numbers),
            )
            for position, each in enumerate(goods, start=1)
        )
        return record

    async def _out_of_stock(
        self,
        record: PurchaseReturn,
        goods: Sequence[GoingBack],
        lines: Mapping[uuid.UUID, GoodsReceiptLine],
        ordered: Mapping[uuid.UUID, OrderedLine],
        permission: str,
    ) -> uuid.UUID | None:
        stocked = []
        for each in goods:
            line = lines[each.receipt_line_id]
            product_id = ordered[line.purchase_order_line_id].stocked_id
            if product_id is not None and each.location_id is not None:
                stocked.append(
                    Goods(
                        *(each.field, product_id, each.quantity, each.location_id),
                        *(line.lot_number, each.serial_numbers),
                    )
                )
        if not stocked or record.warehouse_id is None:
            return None
        stock = PurchasedStock(self.session, await self.desk.scope(permission))
        source = Source(PURCHASE_RETURN, record.id)
        return await stock.send_back(record.warehouse_id, stocked, source)


def _check(
    goods: Sequence[GoingBack],
    lines: Mapping[uuid.UUID, GoodsReceiptLine],
    ordered: Mapping[uuid.UUID, OrderedLine],
) -> None:
    """They came with this receipt, and didn't go back yet."""
    details, over = [], []
    left = {line_id: line.quantity - line.returned_quantity for line_id, line in lines.items()}
    for each in goods:
        line = lines.get(each.receipt_line_id)
        if line is None:
            field = f"{each.field}.receipt_line_id"
            details.append(field_detail(field, FieldErrorCode.INVALID_REFERENCE))
            continue
        stocked = ordered[line.purchase_order_line_id].stocked_id is not None
        problems = stock_problems(stocked, each.location_id, serial_numbers=each.serial_numbers)
        if stocked and not {*each.serial_numbers} <= {*line.serial_numbers}:
            problems.append(("serial_numbers", FieldErrorCode.INVALID_REFERENCE))
        details += [field_detail(f"{each.field}.{name}", code) for name, code in problems]
        if each.quantity > left[line.id]:
            params = {"left": f"{left[line.id]:f}"}
            field = f"{each.field}.{each.quantity_field}"
            over.append(field_detail(field, FieldErrorCode.OUT_OF_RANGE, params))
        left[line.id] = max(left[line.id] - each.quantity, Decimal(0))
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
    if over:
        raise procurement_error(ProcurementError.EXCEEDS_RECEIPT, *over)
