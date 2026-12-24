"""Costs that become known after the goods came in, such as freight and customs (D-171), in the
caller's transaction.

The weighted average doesn't know which receipt an item came with. So a cost goes to as much of the
product as is still in stock, up to the quantity that it was paid for, and the rest is a variance:
it belongs to what has left already.
"""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.modules.inventory.models import StockRevaluation
from app.modules.inventory.services import costing
from app.modules.inventory.services.ledger import StockLedger
from app.modules.inventory.services.sources import Source
from app.shared.repositories.records import RecordRepository


@dataclass(frozen=True, slots=True)
class AddedCost:
    product_id: uuid.UUID
    # What the cost was paid for.
    quantity: Decimal
    # In the base currency, to its minor units.
    amount: Decimal


class StockCosts:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.ledger = StockLedger(session, organization_id)
        self.revaluations = RecordRepository(session, StockRevaluation, organization_id)

    async def add(self, costs: Sequence[AddedCost], source: Source) -> list[Decimal]:
        """How much of each is now in what the stock is worth."""
        await self._open({each.product_id for each in costs})
        # Two costs of one product share what is in stock.
        left = {id_: max(cost.quantity, Decimal(0)) for id_, cost in self.ledger.costs.items()}
        values = []
        for each in costs:
            carried = min(each.quantity, left[each.product_id])
            left[each.product_id] -= carried
            value = self._share(each.amount, carried, each.quantity)
            change = StockRevaluation(
                product_id=each.product_id,
                quantity=carried,
                value=value,
                variance=each.amount - value,
            )
            self._record(change, source)
            values.append(value)
        await self.session.flush()
        return values

    async def take_back(self, source: Source) -> None:
        """As much of it as what is in stock still carries."""
        added = await self.revaluations.all(
            StockRevaluation.source_id == source.id,
            StockRevaluation.source_type == source.type,
            StockRevaluation.reverses_id.is_(None),
            order_by=(StockRevaluation.id,),
        )
        await self._open({each.product_id for each in added})
        for each in added:
            cost = self.ledger.costs[each.product_id]
            carried = min(each.quantity, max(cost.quantity, Decimal(0)))
            value = Decimal(0)
            if carried:
                # Never more than all there is: cheaper goods may have come since.
                value = min(self._share(each.value, carried, each.quantity), cost.value)
            rest = each.value + each.variance - value
            change = StockRevaluation(
                product_id=each.product_id,
                quantity=carried,
                value=-value,
                variance=-rest,
                reverses_id=each.id,
            )
            self._record(change, source)
        await self.session.flush()

    async def _open(self, product_ids: Collection[uuid.UUID]) -> None:
        if product_ids:
            await self.ledger.open(product_ids)

    def _share(self, amount: Decimal, part: Decimal, whole: Decimal) -> Decimal:
        if not part:
            return Decimal(0)
        return costing.share_of(amount, part, whole, self.ledger.minor_units)

    def _record(self, change: StockRevaluation, source: Source) -> None:
        cost, value = self.ledger.costs[change.product_id], change.value
        if value:
            if not costing.fits(cost, Decimal(0), value):
                raise AppError(ErrorCode.VALIDATION_ERROR)
            costing.revalue(cost, value)
        change.id, change.organization_id = uuid.uuid7(), self.organization_id
        change.currency_code = self.ledger.currency_code
        change.source_type, change.source_id = source.type, source.id
        self.session.add(change)
