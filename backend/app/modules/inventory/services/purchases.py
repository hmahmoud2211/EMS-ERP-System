"""Stock that comes from a supplier and goes back to one (D-170), for the module that purchases.

The purchase's own record says whose it is and what it was bought for. The moves are written here,
in the caller's transaction, and by the same ledger as every other move (D-162). The caller checks
the permission, and gives the scope of its grant, which has to reach the warehouse.
"""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.enums import MoveKind, SerialStatus
from app.modules.inventory.services.ledger import StockLedger
from app.modules.inventory.services.lines import Bin, Line, LineChecks
from app.modules.inventory.services.operations import check_warehouse
from app.modules.inventory.services.sources import Source
from app.modules.inventory.services.tracked import TrackedItems, places
from app.shared.services.scope import OrgScope


@dataclass(frozen=True, slots=True)
class Goods:
    """Some of a product, with what tells the items apart, in one bin."""

    # The field of the caller's request, such as `lines.0`.
    field: str
    product_id: uuid.UUID
    quantity: Decimal
    location_id: uuid.UUID
    lot_number: str | None = None
    serial_numbers: Sequence[str] = ()


@dataclass(frozen=True, slots=True)
class BoughtGoods(Goods):
    expires_on: date | None = None
    # In the organization's base currency.
    unit_cost: Decimal = Decimal(0)


class PurchasedStock:
    def __init__(self, session: AsyncSession, scope: OrgScope) -> None:
        self.session = session
        self.scope = scope
        self.ledger = StockLedger(session, scope.organization_id)
        self.checks = LineChecks(session, scope.organization_id)
        self.tracked = TrackedItems(session, scope.organization_id)

    async def receive(
        self, warehouse_id: uuid.UUID, goods: Sequence[BoughtGoods], source: Source
    ) -> uuid.UUID:
        """The operation's id."""
        lines = await self._open(warehouse_id, goods, arrives=True)
        items = [self.tracked.named(line) for line in lines]
        await self.ledger.load([each for some in items for each in some], places(lines))
        for bought, some in zip(goods, items, strict=True):
            for item in some:
                self.ledger.receive(item, bought.location_id, bought.unit_cost)
        operation = await self.ledger.close(MoveKind.RECEIPT, warehouse_id, None, source=source)
        return operation.id

    async def send_back(
        self, warehouse_id: uuid.UUID, goods: Sequence[Goods], source: Source
    ) -> uuid.UUID:
        """From any bin of the warehouse, one for damaged stock too. The caller knows
        that these are the supplier's."""
        lines = await self._open(warehouse_id, goods, arrives=False)
        items = [self.tracked.known(line, SerialStatus.SENT_BACK) for line in lines]
        await self.ledger.load([each for some in items for each in some], places(lines))
        for back, some in zip(goods, items, strict=True):
            for item in some:
                self.ledger.send_back(item, back.location_id)
        operation = await self.ledger.close(
            MoveKind.SUPPLIER_RETURN, warehouse_id, None, source=source
        )
        return operation.id

    async def _open(
        self, warehouse_id: uuid.UUID, goods: Sequence[Goods], *, arrives: bool
    ) -> list[Line]:
        await check_warehouse(
            self.session, self.scope, "warehouse_id", warehouse_id, arrives=arrives
        )
        lines = [
            Line(
                each.field,
                each.product_id,
                each.quantity,
                each.lot_number,
                each.serial_numbers,
                (Bin("location_id", each.location_id, warehouse_id, arrives=arrives),),
                each.expires_on if isinstance(each, BoughtGoods) else None,
            )
            for each in goods
        ]
        await self.checks.check_bins(lines)
        await self.checks.check_products(lines, new=arrives)
        self.checks.raise_if_any(lines)
        await self.ledger.open({line.product_id for line in lines})
        await self.tracked.load(lines)
        return lines
