"""Reads the lines of a stock operation (D-162): the products, bins, and quantities they name, and
then their lots and serial numbers. Everything that is wrong with them is told at once."""

import uuid
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.inventory.enums import ProductKind, Tracking
from app.modules.inventory.models import Product, StorageLocation, UnitOfMeasure
from app.modules.organizations.interface import RecordStatus
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck
from app.shared.services.rounding import rounded

# In one operation, so that it stays one short transaction.
MAX_MOVES: Final = 500


@dataclass(frozen=True, slots=True)
class Bin:
    """A bin that a line names."""

    # The line's field, such as `location_id`.
    field: str
    id: uuid.UUID
    warehouse_id: uuid.UUID
    # Whether something comes in, which needs a bin in use.
    arrives: bool
    # Whether what is taken is to be used, which nothing in a bin for damaged stock is.
    to_use: bool = False


@dataclass(frozen=True, slots=True)
class Line:
    field: str
    product_id: uuid.UUID
    quantity: Decimal
    lot_number: str | None
    serial_numbers: Sequence[str]
    bins: Sequence[Bin]
    # Of a receipt's lot.
    expires_on: date | None = None
    # What the request calls them.
    quantity_field: str = "quantity"
    serial_field: str = "serial_numbers"

    def at(self, name: str) -> str:
        """The path of one of its fields. A request for one place has no lines."""
        return f"{self.field}.{name}" if self.field else name


class LineChecks:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.references = ReferenceCheck()

    async def check_products(
        self, lines: Collection[Line], *, new: bool = False
    ) -> dict[uuid.UUID, Product]:
        """The products, which stay as they are until this transaction ends. `new` stock is only
        of products in use; what is left of the others may still be moved."""
        products = await self._records(Product).among(
            {line.product_id for line in lines}, share=True
        )
        units = await self._records(UnitOfMeasure).among(
            {product.unit_id for product in products.values()}
        )
        for line in lines:
            product = products.get(line.product_id)
            field = line.at("product_id")
            if product is None or (new and product.status != RecordStatus.ACTIVE):
                self.references.check(field, product)
            elif product.kind == ProductKind.SERVICE:
                self.wrong(field, FieldErrorCode.INVALID_CHOICE, "service_not_stocked")
            else:
                self._check_tracking(line, product.tracking)
                self.check_quantity(line, units[product.unit_id].decimal_places)
        return products

    async def check_bins(self, lines: Collection[Line]) -> None:
        """Each in the warehouse it should be in. They stay in use until this transaction ends."""
        bins = await self._records(StorageLocation).among(
            {each.id for line in lines for each in line.bins}, share=True
        )
        for line in lines:
            for named in line.bins:
                known = bins.get(named.id)
                field = line.at(named.field)
                if known is None or known.warehouse_id != named.warehouse_id:
                    self.wrong(field, FieldErrorCode.INVALID_REFERENCE)
                    continue
                if named.arrives:
                    self.references.check(field, known)
                if named.to_use and known.holds_damaged:
                    self.wrong(field, FieldErrorCode.INVALID_CHOICE, "damaged_stock")
            if len(line.bins) > 1 and len({each.id for each in line.bins}) == 1:
                field = line.at(line.bins[-1].field)
                self.wrong(field, FieldErrorCode.INVALID_CHOICE, "same_location")

    def check_quantity(self, line: Line, decimal_places: int) -> None:
        if rounded(line.quantity, decimal_places) != line.quantity:
            self.wrong(line.at(line.quantity_field), FieldErrorCode.INVALID_FORMAT, "too_fine")

    def raise_if_any(self, lines: Collection[Line]) -> None:
        if sum(max(1, len(line.serial_numbers)) for line in lines) > MAX_MOVES:
            self.wrong("lines", FieldErrorCode.TOO_LONG)
        self.references.raise_if_any()

    def _check_tracking(self, line: Line, tracking: str) -> None:
        lot, serials = line.at("lot_number"), line.at(line.serial_field)
        if tracking == Tracking.LOT and line.lot_number is None:
            self.wrong(lot, FieldErrorCode.REQUIRED, "needs_lot")
        if tracking != Tracking.LOT and line.lot_number is not None:
            self.wrong(lot, FieldErrorCode.INVALID_CHOICE, "not_tracked_so")
        if tracking != Tracking.LOT and line.expires_on is not None:
            self.wrong(line.at("expires_on"), FieldErrorCode.INVALID_CHOICE, "not_tracked_so")
        if tracking != Tracking.SERIAL and line.serial_numbers:
            self.wrong(serials, FieldErrorCode.INVALID_CHOICE, "not_tracked_so")
        if tracking == Tracking.SERIAL and (
            len(set(line.serial_numbers)) != len(line.serial_numbers)
            or len(line.serial_numbers) != line.quantity
        ):
            self.wrong(serials, FieldErrorCode.REQUIRED, "needs_serials")

    def wrong(self, field: str, code: FieldErrorCode, message: str | None = None) -> None:
        key = f"errors.inventory.{message}" if message else None
        self.references.details.append(field_detail(field, code, message_key=key))

    def _records(self, model: Any) -> RecordRepository[Any]:
        return RecordRepository(self.session, model, self.organization_id)


def not_in_stock(field: str) -> AppError:
    """A lot or a serial number that nobody received: there is none of it to move."""
    detail = field_detail(
        field, FieldErrorCode.INVALID_REFERENCE, message_key="errors.insufficient_stock"
    )
    return AppError(ErrorCode.INSUFFICIENT_STOCK, details=[detail])
