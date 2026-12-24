"""Who sees goods receipts and their returns, and who writes them down (D-170).

Whoever sees an order sees what came for it, and so does whoever sees the warehouse it came to.
Everything that is written down locks the order first, so two deliveries wait for each other.
"""

import uuid
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import ColumnElement, false, or_, select

from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.inventory.interface import in_warehouses
from app.modules.procurement import permissions
from app.modules.procurement.models import (
    GoodsReceipt,
    GoodsReceiptLine,
    PurchaseOrder,
    PurchaseReturn,
    PurchaseReturnLine,
    QualityInspection,
    QualityInspectionLine,
)
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.order_desk import OrderDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.scope import OrgScope


class ReceiptDesk:
    def __init__(self, orders: OrderDesk) -> None:
        self.orders = orders
        self.session = orders.session
        self.organization_id = orders.organization_id
        self.user_id = orders.user_id
        session, organization_id = self.session, self.organization_id
        self.receipts = RecordRepository(session, GoodsReceipt, organization_id)
        self.lines = RecordRepository(session, GoodsReceiptLine, organization_id)
        self.inspections = RecordRepository(session, QualityInspection, organization_id)
        self.inspected = RecordRepository(session, QualityInspectionLine, organization_id)
        self.returns = RecordRepository(session, PurchaseReturn, organization_id)
        self.returned = RecordRepository(session, PurchaseReturnLine, organization_id)

    async def scope(self, permission: str) -> OrgScope:
        """Of a grant that the router checked."""
        return found(await self.orders.requests.scope(permission))

    async def reached(self, permission: str = permissions.VIEW) -> ColumnElement[bool]:
        scope = await self.orders.requests.scope(permission)
        if scope is None:
            return false()
        orders = select(PurchaseOrder.id).where(
            PurchaseOrder.organization_id == self.organization_id,
            await self.orders.reached(permission),
        )
        return or_(
            GoodsReceipt.purchase_order_id.in_(orders),
            in_warehouses(scope, GoodsReceipt.warehouse_id),
        )

    async def page(self, query: ListQuery) -> Page[GoodsReceipt]:
        return await paginate(self.session, self.receipts.scoped(await self.reached()), query)

    async def page_of_returns(self, query: ListQuery) -> Page[PurchaseReturn]:
        receipts = select(GoodsReceipt.id).where(
            GoodsReceipt.organization_id == self.organization_id, await self.reached()
        )
        statement = self.returns.scoped(PurchaseReturn.goods_receipt_id.in_(receipts))
        return await paginate(self.session, statement, query)

    async def seen(self, receipt_id: uuid.UUID) -> GoodsReceipt | None:
        return await self.receipts.one(GoodsReceipt.id == receipt_id, await self.reached())

    async def seen_return(self, return_id: uuid.UUID) -> PurchaseReturn | None:
        record = await self.returns.get(return_id)
        if record is None or await self.seen(record.goods_receipt_id) is None:
            return None
        return record

    async def order_for(self, order_id: uuid.UUID) -> PurchaseOrder:
        """Locked, for a delivery by whoever may receive for it."""
        reached = await self.orders.reached(permissions.RECEIPTS_CREATE)
        if not await self.orders.orders.any(PurchaseOrder.id == order_id, reached):
            raise invalid("purchase_order_id")
        return await self.orders.to_change(order_id)

    async def to_change(
        self, receipt_id: uuid.UUID, permission: str
    ) -> tuple[PurchaseOrder, GoodsReceipt] | None:
        """The order locked, and then the receipt. None: the grant doesn't reach it, or there is
        none."""
        reached = await self.reached(permission)
        receipt = await self.receipts.one(GoodsReceipt.id == receipt_id, reached)
        if receipt is None:
            if await self.seen(receipt_id) is not None:
                raise AppError(ErrorCode.PERMISSION_DENIED)
            return None
        order = await self.orders.to_change(receipt.purchase_order_id)
        return order, receipt

    async def lines_of(self, receipt_id: uuid.UUID) -> dict[uuid.UUID, GoodsReceiptLine]:
        lines = await self.lines.all(
            GoodsReceiptLine.goods_receipt_id == receipt_id,
            order_by=(GoodsReceiptLine.position,),
        )
        return {line.id: line for line in lines}


def check_day(field: str, day: date) -> None:
    """Not after today, wherever the caller is."""
    if day > (datetime.now(UTC) + timedelta(days=1)).date():
        raise invalid(field, FieldErrorCode.OUT_OF_RANGE)
