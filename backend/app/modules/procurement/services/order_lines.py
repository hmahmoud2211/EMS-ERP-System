"""What an order has of its purchase request's lines (D-169): never more than was approved, with
what other orders have, and each at a price."""

import uuid
from collections.abc import Mapping, Sequence
from decimal import Decimal

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.inventory.interface import WantedItem, check_items
from app.modules.procurement.enums import PriceBasis
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import PurchaseOrder, PurchaseOrderLine, PurchaseRequestLine
from app.modules.procurement.repositories.orders import (
    lines_with_requested,
    ordered_of,
    quoted_prices,
)
from app.modules.procurement.schemas.orders import PurchaseOrderLineWrite
from app.modules.procurement.schemas.requests import MAX_TOTAL
from app.modules.procurement.services.comparison import line_amount
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.order_desk import OrderDesk


class OrderLines:
    def __init__(self, desk: OrderDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def write(
        self, order: PurchaseOrder, lines: Sequence[PurchaseOrderLineWrite] | None
    ) -> None:
        """All of them, in place of those it has, with the purchase request locked. None: what the
        quotation has and isn't ordered yet."""
        requested = await self._requested(order)
        quoted = await self.quoted(order)
        if lines is None:
            lines = await self._rest(order, requested, quoted)
        _check_named(lines, requested)
        prices = _prices(lines, quoted)
        await self._check(
            order, [(requested[each.request_line_id], each.quantity) for each in lines]
        )
        for line in await self.desk.lines.all(PurchaseOrderLine.purchase_order_id == order.id):
            await self.session.delete(line)
        total = sum(
            (line_amount(each.quantity, price) for each, price in zip(lines, prices, strict=True)),
            Decimal(0),
        )
        if total > MAX_TOTAL:
            raise invalid("lines", FieldErrorCode.OUT_OF_RANGE)
        order.lines_total, order.total = total, total + order.delivery_cost
        self.session.add(order)
        await self.session.flush()
        self.session.add_all(
            PurchaseOrderLine(
                id=uuid.uuid7(),
                organization_id=order.organization_id,
                purchase_order_id=order.id,
                purchase_request_line_id=each.request_line_id,
                quantity=each.quantity,
                unit_price=price,
                expected_on=each.expected_on,
                note=each.note,
            )
            for each, price in zip(lines, prices, strict=True)
        )

    async def check_again(self, order: PurchaseOrder) -> None:
        """Before it goes for approval: other orders, or the catalogue, may have changed."""
        lines = await lines_with_requested(self.session, order.organization_id, order.id)
        await self._check(order, [(requested, line.quantity) for line, requested in lines])

    async def quoted(self, order: PurchaseOrder) -> dict[uuid.UUID, Decimal]:
        if order.quotation_id is None:
            return {}
        return await quoted_prices(self.session, order.organization_id, order.quotation_id)

    async def basis(self, order: PurchaseOrder) -> PriceBasis:
        """What the approvers are told about its prices."""
        if order.quotation_id is None:
            return PriceBasis.UNQUOTED
        quotation = await self.desk.sourcing.quotations.get(order.quotation_id)
        quoted = await self.quoted(order)
        lines = await self.desk.lines.all(PurchaseOrderLine.purchase_order_id == order.id)
        above = any(
            line.purchase_request_line_id not in quoted
            or line.unit_price > quoted[line.purchase_request_line_id]
            for line in lines
        )
        if above or quotation is None or order.delivery_cost > quotation.delivery_cost:
            return PriceBasis.ABOVE_QUOTATION
        return PriceBasis.QUOTED

    async def _requested(self, order: PurchaseOrder) -> dict[uuid.UUID, PurchaseRequestLine]:
        lines = await self.desk.requests.lines_of(order.purchase_request_id)
        return {line.id: line for line in lines}

    async def _rest(
        self,
        order: PurchaseOrder,
        requested: Mapping[uuid.UUID, PurchaseRequestLine],
        quoted: Mapping[uuid.UUID, Decimal],
    ) -> list[PurchaseOrderLineWrite]:
        ordered = await self._ordered(order)
        rest = {
            line_id: line.quantity - ordered.get(line_id, Decimal(0))
            for line_id, line in requested.items()
            if line_id in quoted
        }
        lines = [
            PurchaseOrderLineWrite(request_line_id=line_id, quantity=quantity)
            for line_id, quantity in rest.items()
            if quantity > 0
        ]
        if not lines:
            raise procurement_error(ProcurementError.ALREADY_ORDERED)
        return lines

    async def _ordered(self, order: PurchaseOrder) -> dict[uuid.UUID, Decimal]:
        return await ordered_of(
            self.session, order.organization_id, order.purchase_request_id, order.id
        )

    async def _check(
        self, order: PurchaseOrder, wanted: Sequence[tuple[PurchaseRequestLine, Decimal]]
    ) -> None:
        ordered = await self._ordered(order)
        items, details = [], []
        for index, (line, quantity) in enumerate(wanted):
            unit_id = line.unit_id if line.product_id is None else None
            items.append(WantedItem(f"lines.{index}", quantity, line.product_id, unit_id))
            left = line.quantity - ordered.get(line.id, Decimal(0))
            if quantity > left:
                params = {"left": f"{max(left, Decimal(0)):f}"}
                details.append(
                    field_detail(f"lines.{index}.quantity", FieldErrorCode.OUT_OF_RANGE, params)
                )
        if details:
            raise procurement_error(ProcurementError.QUANTITY_EXCEEDED, *details)
        await check_items(self.session, order.organization_id, items)


def _check_named(
    lines: Sequence[PurchaseOrderLineWrite], requested: Mapping[uuid.UUID, PurchaseRequestLine]
) -> None:
    seen: set[uuid.UUID] = set()
    for index, line in enumerate(lines):
        field = f"lines.{index}.request_line_id"
        if line.request_line_id not in requested:
            raise invalid(field)
        if line.request_line_id in seen:
            raise invalid(field, FieldErrorCode.NOT_UNIQUE)
        seen.add(line.request_line_id)


def _prices(
    lines: Sequence[PurchaseOrderLineWrite], quoted: Mapping[uuid.UUID, Decimal]
) -> list[Decimal]:
    prices, details = [], []
    for index, line in enumerate(lines):
        price = line.unit_price
        if price is None:
            price = quoted.get(line.request_line_id)
        if price is None:
            details.append(field_detail(f"lines.{index}.unit_price", FieldErrorCode.REQUIRED))
        else:
            prices.append(price)
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
    return prices
