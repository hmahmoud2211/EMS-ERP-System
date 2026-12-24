"""Goods receipts (D-170, BUSINESS_WORKFLOWS B7): what a supplier delivered of an order, whole or in
part. What is kept in stock comes in with the same transaction, at the order's price in the base
currency."""

import uuid
from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.finance.interface import rates_to_base
from app.modules.inventory.interface import (
    BoughtGoods,
    PurchasedStock,
    Source,
    check_warehouse,
)
from app.modules.procurement import permissions
from app.modules.procurement.enums import ORDER_OPEN
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    GOODS_RECEIPT,
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseOrder,
)
from app.modules.procurement.schemas.receipts import GoodsReceiptCreate, GoodsReceiptLineWrite
from app.modules.procurement.schemas.requests import MAX_TOTAL
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.numbers import next_receipt_number
from app.modules.procurement.services.receipt_desk import ReceiptDesk, check_day
from app.modules.procurement.services.received import (
    OrderedLine,
    ordered_lines,
    settle,
    stock_problems,
)
from app.shared.services.rounding import rounded

# Of a cost, and as many as a stored amount has.
_PLACES: Final = 4


class GoodsReceiving:
    def __init__(self, desk: ReceiptDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, payload: GoodsReceiptCreate) -> GoodsReceipt:
        desk = self.desk
        check_day("received_on", payload.received_on)
        order = await desk.order_for(payload.purchase_order_id)
        if order.status not in ORDER_OPEN:
            raise procurement_error(ProcurementError.ORDER_NOT_OPEN)
        ordered = await ordered_lines(desk.orders, order)
        _check_lines(payload.lines, ordered)
        rate = await self._rate(order, payload)
        receipt = GoodsReceipt(
            id=uuid.uuid7(),
            organization_id=desk.organization_id,
            purchase_order_id=order.id,
            warehouse_id=payload.warehouse_id or order.warehouse_id,
            received_on=payload.received_on,
            received_by_id=desk.user_id,
            delivery_note=payload.delivery_note,
            note=payload.note,
            exchange_rate=rate,
        )
        lines = [
            GoodsReceiptLine(
                id=uuid.uuid7(),
                organization_id=desk.organization_id,
                goods_receipt_id=receipt.id,
                position=position,
                purchase_order_line_id=each.order_line_id,
                quantity=each.quantity,
                location_id=each.location_id,
                lot_number=each.lot_number,
                serial_numbers=each.serial_numbers,
                unit_cost=_cost(position - 1, ordered[each.order_line_id], rate),
            )
            for position, each in enumerate(payload.lines, start=1)
        ]
        receipt.stock_operation_id = await self._into_stock(receipt, payload.lines, lines, ordered)
        for each in payload.lines:
            ordered[each.order_line_id].line.received_quantity += each.quantity
        settle(order, ordered)
        # Last, since everybody who receives something in the organization waits for it.
        receipt.number = await next_receipt_number(self.session, desk.organization_id)
        self.session.add(receipt)
        await self.session.flush()
        self.session.add_all(lines)
        await self.session.commit()
        return receipt

    async def _rate(self, order: PurchaseOrder, payload: GoodsReceiptCreate) -> Decimal:
        """Of the day the goods came. Without one, their cost isn't guessed."""
        code = order.currency_code
        known = await rates_to_base(
            self.session, self.desk.organization_id, {code}, payload.received_on
        )
        if code not in known.rates:
            detail = field_detail("received_on", FieldErrorCode.INCORRECT, {"currency": code})
            raise procurement_error(ProcurementError.RATE_UNKNOWN, detail)
        return known.rates[code]

    async def _into_stock(
        self,
        receipt: GoodsReceipt,
        written: Sequence[GoodsReceiptLineWrite],
        lines: Sequence[GoodsReceiptLine],
        ordered: Mapping[uuid.UUID, OrderedLine],
    ) -> uuid.UUID | None:
        """The stock's operation, or None when nothing of it is kept in stock."""
        scope = await self.desk.scope(permissions.RECEIPTS_CREATE)
        goods = []
        for index, (each, line) in enumerate(zip(written, lines, strict=True)):
            product_id = ordered[each.order_line_id].stocked_id
            if product_id is not None and each.location_id is not None:
                goods.append(
                    BoughtGoods(
                        f"lines.{index}",
                        product_id,
                        each.quantity,
                        each.location_id,
                        each.lot_number,
                        each.serial_numbers,
                        each.expires_on,
                        line.unit_cost,
                    )
                )
        if receipt.warehouse_id is None:
            if goods:
                raise invalid("warehouse_id", FieldErrorCode.REQUIRED)
            return None
        if not goods:
            with self.session.no_autoflush:
                await check_warehouse(self.session, scope, "warehouse_id", receipt.warehouse_id)
            return None
        return await PurchasedStock(self.session, scope).receive(
            receipt.warehouse_id, goods, Source(GOODS_RECEIPT, receipt.id)
        )


def _check_lines(
    lines: Sequence[GoodsReceiptLineWrite], ordered: Mapping[uuid.UUID, OrderedLine]
) -> None:
    """What is wrong with the lines is told at once, and then what is more than was ordered."""
    details, left = [], {line_id: each.left for line_id, each in ordered.items()}
    over = []
    for index, line in enumerate(lines):
        field = f"lines.{index}"
        known = ordered.get(line.order_line_id)
        if known is None:
            details.append(field_detail(f"{field}.order_line_id", FieldErrorCode.INVALID_REFERENCE))
            continue
        problems = stock_problems(
            known.stocked_id is not None,
            line.location_id,
            lot_number=line.lot_number,
            serial_numbers=line.serial_numbers,
            expires_on=line.expires_on,
        )
        details += [field_detail(f"{field}.{name}", code) for name, code in problems]
        if line.quantity > left[line.order_line_id]:
            params = {"left": f"{left[line.order_line_id]:f}"}
            over.append(field_detail(f"{field}.quantity", FieldErrorCode.OUT_OF_RANGE, params))
        left[line.order_line_id] = max(left[line.order_line_id] - line.quantity, Decimal(0))
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
    if over:
        raise procurement_error(ProcurementError.EXCEEDS_ORDER, *over)


def _cost(index: int, ordered: OrderedLine, rate: Decimal) -> Decimal:
    cost = rounded(ordered.line.unit_price * rate, _PLACES)
    if cost > MAX_TOTAL:
        raise invalid(f"lines.{index}.quantity", FieldErrorCode.OUT_OF_RANGE)
    return cost
