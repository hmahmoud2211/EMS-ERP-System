"""What is in the bins that an operation uses, locked until it ends (D-162, D-163).

Only what is free leaves a bin: neither what is reserved, except by the issue it is kept for, nor
more than there is, except as far as an approved exception lets it go below zero.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from decimal import Decimal
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.inventory.models import StockQuant
from app.modules.inventory.repositories.stock import StockRepository

NOTHING: Final = Decimal(0)
type Place = tuple[uuid.UUID | None, ...]


@dataclass(frozen=True, slots=True)
class Item:
    """What one move carries: some of a product, some of a lot, or one numbered item."""

    # The field of the request it comes from, such as `lines.0`, for what is wrong with it.
    field: str
    product_id: uuid.UUID
    quantity: Decimal
    lot_id: uuid.UUID | None = None
    serial_id: uuid.UUID | None = None

    def key(self, location_id: uuid.UUID) -> Place:
        return self.product_id, location_id, self.lot_id, self.serial_id


class Bins:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.stock = StockRepository(session, organization_id)
        self.quants: dict[Place, StockQuant] = {}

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

    def at(self, item: Item, location_id: uuid.UUID) -> StockQuant:
        """The row of this place, made where there is none yet. `keep` writes it."""
        key = item.key(location_id)
        if key not in self.quants:
            self.quants[key] = StockQuant(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                product_id=item.product_id,
                location_id=location_id,
                lot_id=item.lot_id,
                serial_id=item.serial_id,
                quantity=NOTHING,
                reserved_quantity=NOTHING,
                negative_limit=NOTHING,
            )
        return self.quants[key]

    def put(self, item: Item, location_id: uuid.UUID) -> None:
        self.at(item, location_id).quantity += item.quantity

    def take(self, item: Item, location_id: uuid.UUID, *, below_zero: bool = False) -> None:
        """`below_zero`: as far as the bin's approved exception goes, if it has one."""
        quant = self.at(item, location_id)
        free = quant.quantity - quant.reserved_quantity
        if below_zero and not quant.reserved_quantity:
            free += quant.negative_limit
        if free < item.quantity:
            raise too_little(f"{item.field}.quantity", max(free, NOTHING))
        quant.quantity -= item.quantity

    def reserve(self, item: Item, location_id: uuid.UUID) -> None:
        quant = self.at(item, location_id)
        free = quant.quantity - quant.reserved_quantity
        if free < item.quantity:
            raise too_little("quantity", max(free, NOTHING))
        quant.reserved_quantity += item.quantity

    def free(self, item: Item, location_id: uuid.UUID) -> None:
        """What was reserved can be used again, or be issued to what it was kept for."""
        self.at(item, location_id).reserved_quantity -= item.quantity

    async def keep(self) -> None:
        """Writes the rows."""
        self.session.add_all(self.quants.values())
        await self.session.flush()


def too_little(field: str, free: Decimal) -> AppError:
    detail = field_detail(
        field,
        FieldErrorCode.OUT_OF_RANGE,
        {"available": format(free, "f")},
        message_key="errors.insufficient_stock",
    )
    return AppError(ErrorCode.INSUFFICIENT_STOCK, details=[detail])
