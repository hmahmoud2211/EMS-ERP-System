"""The one place that moves stock (D-162). It writes the moves, what is in the bins, and what it
cost, all in the caller's transaction, so what is on hand is always the sum of the moves.

A service opens the ledger for the products it moves, which waits for whoever else moves them. It
then loads the bins, records each move, and closes with the operation's number.
"""

import uuid
from collections.abc import Collection
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.inventory.enums import MoveKind
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import ProductCost, StockMove, StockOperation
from app.modules.inventory.services import costing
from app.modules.inventory.services.bins import NOTHING, Bins, Item, too_little
from app.modules.inventory.services.numbers import next_operation_number
from app.modules.inventory.services.sources import Source
from app.modules.organizations.interface import Organization
from app.shared.repositories.reference import get_currency
from app.shared.services.records import found
from app.shared.services.rounding import rounded


class StockLedger:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.bins = Bins(session, organization_id)
        self.costs: dict[uuid.UUID, ProductCost] = {}
        self.moves: list[StockMove] = []
        self.operation_id = uuid.uuid7()
        self.currency_code = ""
        self.minor_units = 0

    async def open(self, product_ids: Collection[uuid.UUID]) -> None:
        organization = await self.session.get_one(Organization, self.organization_id)
        currency = found(await get_currency(self.session, organization.base_currency_code))
        self.currency_code, self.minor_units = currency.code, currency.minor_units
        self.costs = await self.bins.stock.lock_costs(product_ids, currency.code)

    async def load(self, items: Collection[Item], location_ids: Collection[uuid.UUID]) -> None:
        await self.bins.load(items, location_ids)

    def receive(self, item: Item, to: uuid.UUID, unit_cost: Decimal) -> None:
        self._bring_in(MoveKind.RECEIPT, item, to, unit_cost)

    def issue(
        self,
        item: Item,
        origin: uuid.UUID,
        *,
        reservation_id: uuid.UUID | None = None,
        below_zero: bool = False,
    ) -> None:
        """`reservation_id` names what it was kept for, once that has let go of it."""
        if self.costs[item.product_id].average_cost is None:
            raise too_little(f"{item.field}.quantity", NOTHING)  # It was never in stock.
        self.bins.take(item, origin, below_zero=below_zero)
        self._send_out(MoveKind.ISSUE, item, origin).reservation_id = reservation_id

    def send_back(self, item: Item, origin: uuid.UUID) -> None:
        """To its supplier, at the average as everything that goes out: what it was bought for is
        on the purchase's own record."""
        self.bins.take(item, origin)
        self._send_out(MoveKind.SUPPLIER_RETURN, item, origin)

    def lose(self, item: Item, origin: uuid.UUID) -> None:
        """What an approved adjustment says isn't there."""
        self.bins.take(item, origin)
        self._send_out(MoveKind.ADJUSTMENT, item, origin)

    def find(self, item: Item, to: uuid.UUID, unit_cost: Decimal) -> None:
        """What an approved adjustment says is there too."""
        self._bring_in(MoveKind.ADJUSTMENT, item, to, unit_cost)

    async def transfer(self, item: Item, origin: uuid.UUID, to: uuid.UUID) -> None:
        """The organization's stock is worth what it was."""
        self.bins.take(item, origin)
        if item.serial_id is not None and item.key(to) in self.bins.quants:
            # Out of the one bin before it is in the other: the database allows it in one only.
            await self.session.flush()
        self.bins.put(item, to)
        average = self.average(item)
        value = rounded(item.quantity * average, self.minor_units)
        self._record(MoveKind.TRANSFER, item, (origin, to), average, value)

    def give_back(self, item: Item, to: uuid.UUID, issue: StockMove, returned: Decimal) -> None:
        """At what it was issued for: once all of it came back, so did all of its value."""

        def worth(quantity: Decimal) -> Decimal:
            return costing.share_of(issue.value, quantity, issue.quantity, self.minor_units)

        value = worth(returned + item.quantity) - worth(returned)
        move = self._bring_in(MoveKind.RETURN, item, to, issue.unit_cost, value)
        move.returned_move_id = issue.id

    async def close(
        self,
        kind: MoveKind,
        warehouse_id: uuid.UUID,
        note: str | None,
        to_warehouse_id: uuid.UUID | None = None,
        *,
        adjustment_id: uuid.UUID | None = None,
        source: Source | None = None,
    ) -> StockOperation:
        """Writes the operation and its moves. The number comes last, since everybody who records
        something in the organization waits for it."""
        today = datetime.now(UTC).date()
        operation = StockOperation(
            id=self.operation_id,
            organization_id=self.organization_id,
            number=await next_operation_number(self.session, self.organization_id, today),
            kind=kind,
            warehouse_id=warehouse_id,
            to_warehouse_id=to_warehouse_id,
            note=note,
            adjustment_id=adjustment_id,
            source_type=source.type if source else None,
            source_id=source.id if source else None,
        )
        self.session.add(operation)
        await self.bins.keep()  # With the operation, before its moves, which refer to it.
        self.session.add_all(self.moves)
        await self.session.flush()
        return operation

    def unit_cost(self, field: str, product_id: uuid.UUID, stated: Decimal | None) -> Decimal:
        """What was stated, or the average, also of what came in just before. Never a guess."""
        average = self.costs[product_id].average_cost
        unit_cost = average if stated is None else stated
        if unit_cost is None:
            detail = field_detail(f"{field}.unit_cost", FieldErrorCode.REQUIRED)
            raise inventory_error(InventoryError.COST_UNKNOWN, detail)
        return unit_cost

    def average(self, item: Item) -> Decimal:
        # Only for what is in stock, which came in with a cost.
        return self.costs[item.product_id].average_cost or NOTHING

    def _bring_in(
        self,
        kind: MoveKind,
        item: Item,
        to: uuid.UUID,
        unit_cost: Decimal,
        worth: Decimal | None = None,
    ) -> StockMove:
        cost = self.costs[item.product_id]
        value = rounded(item.quantity * unit_cost, self.minor_units) if worth is None else worth
        if not costing.fits(cost, item.quantity, value):
            detail = field_detail(f"{item.field}.quantity", FieldErrorCode.OUT_OF_RANGE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        variance = costing.add(cost, item.quantity, value, self.minor_units)
        self.bins.put(item, to)
        move = self._record(kind, item, (None, to), unit_cost, value)
        move.cost_variance = variance
        return move

    def _send_out(self, kind: MoveKind, item: Item, origin: uuid.UUID) -> StockMove:
        average = self.average(item)
        value = costing.take(self.costs[item.product_id], item.quantity, self.minor_units)
        return self._record(kind, item, (origin, None), average, value)

    def _record(
        self,
        kind: MoveKind,
        item: Item,
        ends: tuple[uuid.UUID | None, uuid.UUID | None],
        unit_cost: Decimal,
        value: Decimal,
    ) -> StockMove:
        move = StockMove(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            operation_id=self.operation_id,
            position=len(self.moves) + 1,
            kind=kind,
            product_id=item.product_id,
            lot_id=item.lot_id,
            serial_id=item.serial_id,
            quantity=item.quantity,
            from_location_id=ends[0],
            to_location_id=ends[1],
            unit_cost=unit_cost,
            value=value,
            cost_variance=NOTHING,
            currency_code=self.currency_code,
        )
        self.moves.append(move)
        return move
