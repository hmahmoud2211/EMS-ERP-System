"""Lots and serial numbers (D-162). A receipt names them for the first time, and every other
operation moves those there are. The ledger is open meanwhile, so no two operations name the same
one of a product at once."""

import uuid
from collections.abc import Iterable, Sequence
from decimal import Decimal
from typing import Final

from sqlalchemy import tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import FieldErrorCode
from app.modules.inventory.enums import SerialStatus
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import Lot, SerialNumber
from app.modules.inventory.services.bins import Item
from app.modules.inventory.services.lines import Line, not_in_stock
from app.shared.repositories.records import RecordRepository

ONE: Final = Decimal(1)


class TrackedItems:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.lots: dict[tuple[uuid.UUID, str], Lot] = {}
        self.serials: dict[tuple[uuid.UUID, str], SerialNumber] = {}

    async def load(self, lines: Sequence[Line]) -> None:
        lots = {(line.product_id, line.lot_number) for line in lines if line.lot_number}
        serials = {(line.product_id, each) for line in lines for each in line.serial_numbers}
        if lots:
            named = tuple_(Lot.product_id, Lot.number).in_(sorted(lots))
            known = await RecordRepository(self.session, Lot, self.organization_id).all(named)
            self.lots = {(lot.product_id, lot.number): lot for lot in known}
        if serials:
            named = tuple_(SerialNumber.product_id, SerialNumber.number).in_(sorted(serials))
            items = RecordRepository(self.session, SerialNumber, self.organization_id)
            self.serials = {(one.product_id, one.number): one for one in await items.all(named)}

    def known(self, line: Line, status: SerialStatus) -> list[Item]:
        """What the line moves, of what was received before. Its serial numbers get the status."""
        if line.serial_numbers:
            return [self._known_serial(line, number, status) for number in line.serial_numbers]
        if line.lot_number is None:
            return [Item(line.field, line.product_id, line.quantity)]
        lot = self.lots.get((line.product_id, line.lot_number))
        if lot is None:
            raise not_in_stock(line.at("lot_number"))
        return [Item(line.field, line.product_id, line.quantity, lot_id=lot.id)]

    def named(self, line: Line) -> list[Item]:
        """What a receipt brings in, with its new lots and serial numbers."""
        if line.serial_numbers:
            return [self._new_serial(line, number) for number in line.serial_numbers]
        if line.lot_number is None:
            return [Item(line.field, line.product_id, line.quantity)]
        lot = self._lot(line, line.lot_number)
        return [Item(line.field, line.product_id, line.quantity, lot_id=lot.id)]

    def found(self, line: Line) -> Item:
        """What an adjustment says is there too: a lot or a serial number that may be new, or one
        that an adjustment took out before. One that is in stock or was issued isn't found: it is
        moved, or returned."""
        numbers = line.serial_numbers
        serial = self.serials.get((line.product_id, numbers[0])) if numbers else None
        if serial is None or serial.status != SerialStatus.SCRAPPED:
            return self.named(line)[0]
        serial.status = SerialStatus.IN_STOCK
        return self._one(line, serial)

    def _known_serial(self, line: Line, number: str, status: SerialStatus) -> Item:
        serial = self.serials.get((line.product_id, number))
        if serial is None or serial.status != SerialStatus.IN_STOCK:
            raise not_in_stock(line.at(line.serial_field))
        serial.status = status
        return self._one(line, serial)

    def _new_serial(self, line: Line, number: str) -> Item:
        key = line.product_id, number
        known = self.serials.get(key)
        if known is not None and known.status == SerialStatus.SENT_BACK:
            known.status = SerialStatus.IN_STOCK
            return self._one(line, known)
        if known is not None:
            field = line.at(line.serial_field)
            detail = field_detail(field, FieldErrorCode.NOT_UNIQUE, {"number": number})
            raise inventory_error(InventoryError.SERIAL_KNOWN, detail)
        serial = SerialNumber(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            product_id=line.product_id,
            number=number,
            status=SerialStatus.IN_STOCK,
        )
        self.session.add(serial)
        self.serials[key] = serial
        return self._one(line, serial)

    def _lot(self, line: Line, number: str) -> Lot:
        key = line.product_id, number
        lot = self.lots.get(key)
        if lot is None:
            lot = Lot(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                product_id=line.product_id,
                number=number,
                expires_on=line.expires_on,
            )
            self.session.add(lot)
            self.lots[key] = lot
        elif lot.expires_on is None:
            lot.expires_on = line.expires_on
        elif line.expires_on not in (None, lot.expires_on):
            detail = field_detail(line.at("expires_on"), FieldErrorCode.INCORRECT)
            raise inventory_error(InventoryError.LOT_EXPIRY_DIFFERS, detail)
        return lot

    def _one(self, line: Line, serial: SerialNumber) -> Item:
        return Item(line.field, line.product_id, ONE, serial_id=serial.id)


def places(lines: Iterable[Line]) -> set[uuid.UUID]:
    """The bins that the lines name."""
    return {each.id for line in lines for each in line.bins}
