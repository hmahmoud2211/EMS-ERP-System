"""A request about one product in one bin (D-163): what is kept there, or may go below zero."""

import uuid
from collections.abc import Sequence
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.models import StorageLocation
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.services.lines import Bin, Line, LineChecks
from app.modules.inventory.services.operations import check_warehouse
from app.shared.repositories.records import RecordRepository


async def read_place(
    session: AsyncSession,
    access: AccessContext,
    *,
    product_id: uuid.UUID,
    location_id: uuid.UUID,
    quantity: Decimal,
    lot_number: str | None,
    serial_numbers: Sequence[str] = (),
    in_use: bool = False,
) -> Line:
    """The place, in a warehouse that the caller's grant reaches and a bin that isn't for damaged
    stock. All of it stays as it is until this transaction ends. `in_use`: the warehouse, the bin,
    and the product have to be."""
    locations = RecordRepository(session, StorageLocation, access.organization_id)
    reached = StockReach(access.scope).in_location(StorageLocation.id)
    location = await locations.one(StorageLocation.id == location_id, reached)
    if location is None:
        detail = field_detail("location_id", FieldErrorCode.INVALID_REFERENCE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    warehouse_id = location.warehouse_id
    await check_warehouse(session, access.scope, "location_id", warehouse_id, arrives=in_use)
    place = Bin("location_id", location_id, warehouse_id, arrives=in_use, to_use=True)
    line = Line(
        "",
        product_id,
        quantity,
        lot_number,
        serial_numbers,
        (place,),
        serial_field="serial_number",
    )
    checks = LineChecks(session, access.organization_id)
    await checks.check_bins([line])
    await checks.check_products([line], new=in_use)
    checks.references.raise_if_any()
    return line
