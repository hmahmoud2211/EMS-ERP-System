"""Returns (D-162): what an issue took comes back into stock, whole or in part, at what it was
issued for. A return names the issue's move, so the lot or the serial number is that move's, and
no more comes back than went out."""

import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.enums import MoveKind, SerialStatus
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import (
    Product,
    SerialNumber,
    StockMove,
    StockOperation,
    UnitOfMeasure,
)
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.repositories.stock import StockRepository
from app.modules.inventory.schemas.operations import ReturnLine, StockReturnCreate
from app.modules.inventory.services.bins import Item
from app.modules.inventory.services.ledger import StockLedger
from app.modules.inventory.services.lines import Bin, Line, LineChecks
from app.modules.inventory.services.operations import check_warehouse
from app.modules.inventory.services.tracked import places
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck


class StockReturns:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.ledger = StockLedger(session, access.organization_id)

    async def give_back(self, payload: StockReturnCreate) -> StockOperation:
        await check_warehouse(
            self.session, self.access.scope, "warehouse_id", payload.warehouse_id, arrives=True
        )
        issues = await self._issues(payload)
        lines = [
            self._line(number, each, issues[each.move_id], payload.warehouse_id)
            for number, each in enumerate(payload.lines)
        ]
        await self._check(lines)
        await self.ledger.open({line.product_id for line in lines})
        items = [
            Item(line.field, line.product_id, line.quantity, issue.lot_id, issue.serial_id)
            for line, issue in zip(lines, (issues[e.move_id] for e in payload.lines), strict=True)
        ]
        await self.ledger.load(items, places(lines))
        # Only now: another return of the same issue would have waited for the ledger.
        stock = StockRepository(self.session, self.organization_id)
        returned = await stock.returned(set(issues))
        for each, item in zip(payload.lines, items, strict=True):
            issue, before = issues[each.move_id], returned.get(each.move_id, Decimal(0))
            if before + item.quantity > issue.quantity:
                params = {"available": format(issue.quantity - before, "f")}
                field = f"{item.field}.quantity"
                detail = field_detail(field, FieldErrorCode.OUT_OF_RANGE, params)
                raise inventory_error(InventoryError.RETURN_EXCEEDS_ISSUE, detail)
            self.ledger.give_back(item, each.location_id, issue, before)
            returned[each.move_id] = before + item.quantity
        await self._back_in_stock(items)
        operation = await self.ledger.close(MoveKind.RETURN, payload.warehouse_id, payload.note)
        await self.session.commit()
        return operation

    async def _issues(self, payload: StockReturnCreate) -> dict[uuid.UUID, StockMove]:
        """The issues' moves, which the caller's grant reaches. A move never changes."""
        moves = RecordRepository(self.session, StockMove, self.organization_id)
        reached = StockReach(self.access.scope).moves()
        wanted = {line.move_id for line in payload.lines}
        found = await moves.all(StockMove.id.in_(wanted), StockMove.kind == MoveKind.ISSUE, reached)
        issues = {move.id: move for move in found}
        references = ReferenceCheck()
        for number, line in enumerate(payload.lines):
            if line.move_id not in issues:
                references.check(f"lines.{number}.move_id", None)
        references.raise_if_any()
        return issues

    def _line(
        self, number: int, line: ReturnLine, issue: StockMove, warehouse_id: uuid.UUID
    ) -> Line:
        to = Bin("location_id", line.location_id, warehouse_id, arrives=True)
        return Line(f"lines.{number}", issue.product_id, line.quantity, None, (), (to,))

    async def _check(self, lines: list[Line]) -> None:
        checks = LineChecks(self.session, self.organization_id)
        await checks.check_bins(lines)
        places_of = await self._decimal_places({line.product_id for line in lines})
        for line in lines:
            checks.check_quantity(line, places_of[line.product_id])
        checks.raise_if_any(lines)

    async def _decimal_places(self, product_ids: set[uuid.UUID]) -> dict[uuid.UUID, int]:
        products = await RecordRepository(self.session, Product, self.organization_id).among(
            product_ids
        )
        units = await RecordRepository(self.session, UnitOfMeasure, self.organization_id).among(
            {product.unit_id for product in products.values()}
        )
        return {each.id: units[each.unit_id].decimal_places for each in products.values()}

    async def _back_in_stock(self, items: list[Item]) -> None:
        serials = RecordRepository(self.session, SerialNumber, self.organization_id)
        numbered = {item.serial_id for item in items if item.serial_id is not None}
        for serial in (await serials.among(numbered)).values():
            serial.status = SerialStatus.IN_STOCK
