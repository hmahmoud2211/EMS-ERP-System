"""What lines of purchasing ask for (D-167): products of the catalogue, or things that aren't in it,
counted in one of its units. Everything that is wrong with them is told at once."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import FieldErrorCode
from app.modules.inventory.models import Product, UnitOfMeasure
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck
from app.shared.services.rounding import rounded


@dataclass(frozen=True, slots=True)
class WantedItem:
    """A line that names a product, or the unit of what it describes: one of the two."""

    # Where it is in the request, such as `lines.0`.
    field: str
    quantity: Decimal
    product_id: uuid.UUID | None = None
    unit_id: uuid.UUID | None = None


async def check_items(
    session: AsyncSession, organization_id: uuid.UUID, items: Sequence[WantedItem]
) -> list[uuid.UUID]:
    """The unit each is counted in, in their order. Products and units are in use, and stay so
    until the caller's transaction ends."""
    products = await RecordRepository(session, Product, organization_id).among(
        {item.product_id for item in items if item.product_id is not None}, share=True
    )
    wanted = {item.unit_id for item in items if item.unit_id is not None}
    wanted |= {product.unit_id for product in products.values()}
    units = await RecordRepository(session, UnitOfMeasure, organization_id).among(
        wanted, share=True
    )
    references, unit_ids = ReferenceCheck(), []
    for item in items:
        if item.product_id is not None:
            product = references.check(f"{item.field}.product_id", products.get(item.product_id))
            unit = units[product.unit_id] if product is not None else None
        elif item.unit_id is not None:
            unit = references.check(f"{item.field}.unit_id", units.get(item.unit_id))
        else:
            unit = references.check(f"{item.field}.unit_id", None)
        if unit is None:
            continue
        unit_ids.append(unit.id)
        if rounded(item.quantity, unit.decimal_places) != item.quantity:
            key = "errors.inventory.too_fine"
            references.details.append(
                field_detail(
                    f"{item.field}.quantity", FieldErrorCode.INVALID_FORMAT, message_key=key
                )
            )
    references.raise_if_any()
    return unit_ids
