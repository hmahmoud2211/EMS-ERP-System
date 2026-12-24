"""The exception to negative stock (D-163): asked for by one person, approved by another, for one
product in one bin, up to a quantity, until it is closed. Without the organization's flag there is
none, and one that was approved before holds nothing."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.enums import SerialStatus, Tracking
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import (
    NegativeStockException,
    Product,
    StockQuant,
    StorageLocation,
)
from app.modules.inventory.permissions import NEGATIVE_STOCK_FLAG
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.schemas.adjustments import NegativeStockExceptionCreate
from app.modules.inventory.services.bins import NOTHING, Item
from app.modules.inventory.services.ledger import StockLedger
from app.modules.inventory.services.one_place import read_place
from app.modules.inventory.services.requests import decide, withdraw
from app.modules.inventory.services.tracked import TrackedItems
from app.shared.models.second_person import DecisionStatus
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.second_person import ApproveRequest, RejectRequest
from app.shared.services.configuration import Configuration
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import ACTIVE, found
from app.shared.services.versioning import ensure_version

ONE_OPEN: Final = {"uq_negative_stock_exceptions_open": "location_id"}


def ensure_allowed(configuration: Configuration) -> None:
    if not configuration.flag(NEGATIVE_STOCK_FLAG.key):
        raise inventory_error(InventoryError.NEGATIVE_STOCK_OFF)


class NegativeStockService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.exceptions = RecordRepository(session, NegativeStockException, access.organization_id)
        self.reached = StockReach(access.scope).in_location(NegativeStockException.location_id)
        self.ledger = StockLedger(session, access.organization_id)

    async def page(self, query: ListQuery) -> Page[NegativeStockException]:
        # Joined for the filter: a bin's warehouse.
        statement = self.exceptions.scoped(self.reached).join(
            StorageLocation, StorageLocation.id == NegativeStockException.location_id
        )
        return await paginate(self.session, statement, query)

    async def get(self, exception_id: uuid.UUID, *, lock: bool = False) -> NegativeStockException:
        mine = NegativeStockException.id == exception_id
        return found(await self.exceptions.one(mine, self.reached, lock=lock))

    async def create(self, payload: NegativeStockExceptionCreate) -> NegativeStockException:
        product = await RecordRepository(self.session, Product, self.organization_id).get(
            payload.product_id
        )
        if product is not None and product.tracking == Tracking.SERIAL:
            detail = field_detail(
                "product_id",
                FieldErrorCode.INVALID_CHOICE,
                message_key="errors.inventory.serial_not_below_zero",
            )
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        line = await read_place(
            self.session,
            self.access,
            product_id=payload.product_id,
            location_id=payload.location_id,
            quantity=payload.quantity,
            lot_number=payload.lot_number,
            in_use=True,
        )
        tracked = TrackedItems(self.session, self.organization_id)
        await tracked.load([line])
        [item] = tracked.known(line, SerialStatus.IN_STOCK)
        exception = NegativeStockException(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            product_id=payload.product_id,
            location_id=payload.location_id,
            lot_id=item.lot_id,
            quantity=payload.quantity,
            reason=payload.reason,
            requested_by_id=self.access.principal.user_id,
        )
        async with guarded_write(self.session, ONE_OPEN):
            self.session.add(exception)
        return await self._committed(exception.id)

    async def approve(
        self, exception_id: uuid.UUID, payload: ApproveRequest
    ) -> NegativeStockException:
        exception = await self.get(exception_id, lock=True)
        decide(exception, self.access, payload.version, DecisionStatus.APPROVED, payload.note)
        await self._check_bin(exception)
        (await self._bin(exception)).negative_limit = exception.quantity
        await self.ledger.bins.keep()
        return await self._committed(exception_id)

    async def reject(
        self, exception_id: uuid.UUID, payload: RejectRequest
    ) -> NegativeStockException:
        exception = await self.get(exception_id, lock=True)
        decide(exception, self.access, payload.version, DecisionStatus.REJECTED, payload.note)
        return await self._committed(exception_id)

    async def cancel(self, exception_id: uuid.UUID, version: int) -> NegativeStockException:
        withdraw(await self.get(exception_id, lock=True), self.access, version)
        return await self._committed(exception_id)

    async def close(self, exception_id: uuid.UUID, version: int) -> NegativeStockException:
        """Ends one that was approved, once the bin isn't below zero any more. It only takes a
        freedom back, so whoever asked for it may do it too."""
        exception = await self.get(exception_id, lock=True)
        ensure_version(exception.version, version)
        if exception.status != DecisionStatus.APPROVED:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        quant = await self._bin(exception)
        if quant.quantity < 0:
            raise inventory_error(InventoryError.STILL_NEGATIVE)
        quant.negative_limit = NOTHING
        exception.status = DecisionStatus.CLOSED
        await self.ledger.bins.keep()
        return await self._committed(exception_id)

    async def _check_bin(self, exception: NegativeStockException) -> None:
        """Still in use, which it stays until this transaction ends: one that goes out of use has
        nothing open."""
        locations = RecordRepository(self.session, StorageLocation, self.organization_id)
        shared = await locations.among({exception.location_id}, share=True)
        if shared[exception.location_id].status != ACTIVE:
            detail = field_detail("location_id", FieldErrorCode.INACTIVE_REFERENCE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])

    async def _bin(self, exception: NegativeStockException) -> StockQuant:
        """What is in the bin, which nobody else moves until this transaction ends."""
        item = Item("", exception.product_id, exception.quantity, exception.lot_id)
        await self.ledger.open({item.product_id})
        await self.ledger.load([item], {exception.location_id})
        return self.ledger.bins.at(item, exception.location_id)

    async def _committed(self, exception_id: uuid.UUID) -> NegativeStockException:
        await self.session.commit()
        return await self.get(exception_id)
