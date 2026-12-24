"""Receipts, issues, and transfers (D-162). Returns are in `returns.py`.

Each is recorded whole, in one transaction, or not at all. It takes its locks in one order: the
warehouses, the bins, the products, what the products cost, and what is in the bins.
"""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.enums import MoveKind, SerialStatus
from app.modules.inventory.models import StockOperation, Warehouse
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.schemas.operations import (
    IssueLine,
    ReceiptLine,
    StockIssueCreate,
    StockReceiptCreate,
    StockTransferCreate,
    TransferLine,
)
from app.modules.inventory.services.access import sees_costs
from app.modules.inventory.services.ledger import StockLedger
from app.modules.inventory.services.lines import Bin, Line, LineChecks
from app.modules.inventory.services.reserved import ReservedStock
from app.modules.inventory.services.tracked import TrackedItems, places
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck
from app.shared.services.scope import OrgScope


class StockOperations:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.ledger = StockLedger(session, access.organization_id)
        self.checks = LineChecks(session, access.organization_id)
        self.tracked = TrackedItems(session, access.organization_id)

    async def receive(self, payload: StockReceiptCreate) -> StockOperation:
        warehouse_id = payload.warehouse_id
        await self._check_warehouse("warehouse_id", warehouse_id, arrives=True)
        lines = [
            _line(number, each, Bin("location_id", each.location_id, warehouse_id, arrives=True))
            for number, each in enumerate(payload.lines)
        ]
        if any(each.unit_cost is not None for each in payload.lines) and not await sees_costs(
            self.session, self.access, warehouse_id
        ):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        await self._open(lines, new=True)
        items = [self.tracked.named(line) for line in lines]
        await self.ledger.load([each for some in items for each in some], places(lines))
        for request, line, some in zip(payload.lines, lines, items, strict=True):
            unit_cost = self.ledger.unit_cost(line.field, line.product_id, request.unit_cost)
            for item in some:
                self.ledger.receive(item, request.location_id, unit_cost)
        return await self._close(MoveKind.RECEIPT, warehouse_id, payload.note)

    async def issue(self, payload: StockIssueCreate, *, below_zero: bool = False) -> StockOperation:
        """`below_zero`: whether the organization lets approved exceptions do so."""
        warehouse_id = payload.warehouse_id
        await self._check_warehouse("warehouse_id", warehouse_id, arrives=False)
        lines = [
            _line(
                number,
                each,
                Bin("location_id", each.location_id, warehouse_id, arrives=False, to_use=True),
            )
            for number, each in enumerate(payload.lines)
        ]
        await self._open(lines)
        kept = ReservedStock(self.session, self.organization_id)
        await kept.lock({each.reservation_id for each in payload.lines if each.reservation_id})
        items = [self.tracked.known(line, SerialStatus.ISSUED) for line in lines]
        await self.ledger.load([each for some in items for each in some], places(lines))
        for request, some in zip(payload.lines, items, strict=True):
            if request.reservation_id is not None:
                kept.consume(self.ledger.bins, request.reservation_id, some, request.location_id)
            for item in some:
                self.ledger.issue(
                    item,
                    request.location_id,
                    reservation_id=request.reservation_id,
                    below_zero=below_zero,
                )
        return await self._close(MoveKind.ISSUE, warehouse_id, payload.note)

    async def transfer(self, payload: StockTransferCreate) -> StockOperation:
        origin, to = payload.warehouse_id, payload.to_warehouse_id
        await self._check_warehouse("warehouse_id", origin, arrives=False)
        await self._check_warehouse("to_warehouse_id", to, arrives=True)
        lines = [
            _line(
                number,
                each,
                Bin("from_location_id", each.from_location_id, origin, arrives=False),
                Bin("to_location_id", each.to_location_id, to, arrives=True),
            )
            for number, each in enumerate(payload.lines)
        ]
        await self._open(lines)
        items = [self.tracked.known(line, SerialStatus.IN_STOCK) for line in lines]
        await self.ledger.load([each for some in items for each in some], places(lines))
        for request, some in zip(payload.lines, items, strict=True):
            for item in some:
                await self.ledger.transfer(item, request.from_location_id, request.to_location_id)
        return await self._close(MoveKind.TRANSFER, origin, payload.note, to)

    async def _check_warehouse(self, field: str, warehouse_id: uuid.UUID, *, arrives: bool) -> None:
        await check_warehouse(self.session, self.access.scope, field, warehouse_id, arrives=arrives)

    async def _open(self, lines: Sequence[Line], *, new: bool = False) -> None:
        """Checks the lines, and then waits for whoever else moves their products."""
        await self.checks.check_bins(lines)
        await self.checks.check_products(lines, new=new)
        self.checks.raise_if_any(lines)
        await self.ledger.open({line.product_id for line in lines})
        await self.tracked.load(lines)

    async def _close(
        self,
        kind: MoveKind,
        warehouse_id: uuid.UUID,
        note: str | None,
        to_warehouse_id: uuid.UUID | None = None,
    ) -> StockOperation:
        operation = await self.ledger.close(kind, warehouse_id, note, to_warehouse_id)
        await self.session.commit()
        return operation


def _line(number: int, line: ReceiptLine | IssueLine | TransferLine, *bins: Bin) -> Line:
    return Line(
        f"lines.{number}",
        line.product_id,
        line.quantity,
        line.lot_number,
        line.serial_numbers,
        bins,
        line.expires_on if isinstance(line, ReceiptLine) else None,
    )


async def check_warehouse(
    session: AsyncSession,
    scope: OrgScope,
    field: str,
    warehouse_id: uuid.UUID,
    *,
    arrives: bool,
) -> None:
    """One that the scope reaches, which stays as it is until this transaction ends. What
    comes in needs one in use."""
    warehouses = RecordRepository(session, Warehouse, scope.organization_id)
    warehouse = (await warehouses.among({warehouse_id}, share=True)).get(warehouse_id)
    reached = StockReach(scope).warehouses()
    if not await warehouses.any(Warehouse.id == warehouse_id, reached):
        warehouse = None
    if warehouse is None or arrives:
        references = ReferenceCheck()
        references.check(field, warehouse)
        references.raise_if_any()
