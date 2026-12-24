"""The one place that moves stock (D-162). It writes the moves, what is in the bins, and what it
cost, all in the caller's transaction, so what is on hand is always the sum of the moves.

A service opens the ledger for the products it moves, which waits for whoever else moves them. It
then loads the bins, records each move, and closes with the operation's number.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.inventory.enums import MoveKind
from app.modules.inventory.models import ProductCost, StockMove, StockOperation, StockQuant
from app.modules.inventory.repositories.stock import StockRepository
from app.modules.inventory.services import costing
from app.modules.inventory.services.numbers import next_operation_number
from app.modules.organizations.interface import Organization
from app.shared.repositories.reference import get_currency
from app.shared.services.records import found
from app.shared.services.rounding import rounded

NOTHING: Final = Decimal(0)


@dataclass(frozen=True, slots=True)
class Item:
    """What one move carries: some of a product, some of a lot, or one numbered item."""

    # The field of the request it comes from, such as `lines.0`, for what is wrong with it.
    field: str
    product_id: uuid.UUID
    quantity: Decimal
    lot_id: uuid.UUID | None = None
    serial_id: uuid.UUID | None = None

    def key(self, location_id: uuid.UUID) -> tuple[uuid.UUID | None, ...]:
        return self.product_id, location_id, self.lot_id, self.serial_id


class StockLedger:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.stock = StockRepository(session, organization_id)
        self.costs: dict[uuid.UUID, ProductCost] = {}
        self.quants: dict[tuple[uuid.UUID | None, ...], StockQuant] = {}
        self.moves: list[StockMove] = []
        self.operation_id = uuid.uuid7()
        self.currency_code = ""
        self.minor_units = 0

    async def open(self, product_ids: Collection[uuid.UUID]) -> None:
        organization = await self.session.get_one(Organization, self.organization_id)
        currency = found(await get_currency(self.session, organization.base_currency_code))
        self.currency_code, self.minor_units = currency.code, currency.minor_units
        self.costs = await self.stock.lock_costs(product_ids, currency.code)

    async def load(self, items: Collection[Item], location_ids: Collection[uuid.UUID]) -> None:
        await self.session.flush()  # New lots and serial numbers, which the bins refer to.
        quants = await self.stock.lock_quants(
            {item.product_id for item in items},
            location_ids,
            {item.serial_id for item in items if item.serial_id is not None},
        )
        self.quants = {
            (each.product_id, each.location_id, each.lot_id, each.serial_id): each
            for each in quants
        }

    def receive(self, item: Item, to: uuid.UUID, unit_cost: Decimal) -> None:
        value = rounded(item.quantity * unit_cost, self.minor_units)
        self._bring_in(item, to, value)
        self._record(MoveKind.RECEIPT, item, (None, to), unit_cost, value)

    def issue(self, item: Item, origin: uuid.UUID) -> None:
        average = self._average(item)
        self._take_out(item, origin)
        value = costing.take(self.costs[item.product_id], item.quantity, self.minor_units)
        self._record(MoveKind.ISSUE, item, (origin, None), average, value)

    async def transfer(self, item: Item, origin: uuid.UUID, to: uuid.UUID) -> None:
        """The organization's stock is worth what it was."""
        self._take_out(item, origin)
        if item.serial_id is not None and item.key(to) in self.quants:
            # Out of the one bin before it is in the other: the database allows it in one only.
            await self.session.flush()
        self._put(item, to)
        cost = self.costs[item.product_id]
        value = costing.share_of(cost.value, item.quantity, cost.quantity, self.minor_units)
        self._record(MoveKind.TRANSFER, item, (origin, to), self._average(item), value)

    def give_back(self, item: Item, to: uuid.UUID, issue: StockMove, returned: Decimal) -> None:
        """At what it was issued for: once all of it came back, so did all of its value."""

        def worth(quantity: Decimal) -> Decimal:
            return costing.share_of(issue.value, quantity, issue.quantity, self.minor_units)

        value = worth(returned + item.quantity) - worth(returned)
        self._bring_in(item, to, value)
        move = self._record(MoveKind.RETURN, item, (None, to), issue.unit_cost, value)
        move.returned_move_id = issue.id

    async def close(
        self,
        kind: MoveKind,
        warehouse_id: uuid.UUID,
        note: str | None,
        to_warehouse_id: uuid.UUID | None = None,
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
        )
        self.session.add(operation)
        self.session.add_all(self.quants.values())
        await self.session.flush()  # Before its moves, which refer to it.
        self.session.add_all(self.moves)
        await self.session.flush()
        return operation

    def _average(self, item: Item) -> Decimal:
        # Only for what is in stock, which came in with a cost.
        return self.costs[item.product_id].average_cost or NOTHING

    def _bring_in(self, item: Item, to: uuid.UUID, value: Decimal) -> None:
        cost = self.costs[item.product_id]
        if not costing.fits(cost, item.quantity, value):
            detail = field_detail(f"{item.field}.quantity", FieldErrorCode.OUT_OF_RANGE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        costing.add(cost, item.quantity, value)
        self._put(item, to)

    def _put(self, item: Item, to: uuid.UUID) -> None:
        key = item.key(to)
        if key not in self.quants:
            self.quants[key] = StockQuant(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                product_id=item.product_id,
                location_id=to,
                lot_id=item.lot_id,
                serial_id=item.serial_id,
                quantity=NOTHING,
            )
        self.quants[key].quantity += item.quantity

    def _take_out(self, item: Item, origin: uuid.UUID) -> None:
        quant = self.quants.get(item.key(origin))
        available = quant.quantity if quant is not None else NOTHING
        if quant is None or available < item.quantity:
            detail = field_detail(
                f"{item.field}.quantity",
                FieldErrorCode.OUT_OF_RANGE,
                {"available": format(available, "f")},
                message_key="errors.insufficient_stock",
            )
            raise AppError(ErrorCode.INSUFFICIENT_STOCK, details=[detail])
        quant.quantity -= item.quantity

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
            currency_code=self.currency_code,
        )
        self.moves.append(move)
        return move
