"""Keeps stock for something, and lets it go (D-163). What is kept stays in its bin, and only an
issue that names the reservation takes it."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.enums import ReservationStatus, SerialStatus
from app.modules.inventory.models import StockReservation, StorageLocation
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.schemas.reservations import StockReservationCreate, StockSourceRef
from app.modules.inventory.services.ledger import StockLedger
from app.modules.inventory.services.one_place import read_place
from app.modules.inventory.services.reserved import held_by
from app.modules.inventory.services.tracked import TrackedItems, places
from app.shared.registries import ModuleRegistry
from app.shared.repositories.records import RecordRepository
from app.shared.services.configuration import Configuration
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class ReservationService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.reservations = RecordRepository(session, StockReservation, access.organization_id)
        self.reached = StockReach(access.scope).in_location(StockReservation.location_id)

    async def page(self, query: ListQuery) -> Page[StockReservation]:
        # Joined for the filter: a bin's warehouse.
        statement = self.reservations.scoped(self.reached).join(
            StorageLocation, StorageLocation.id == StockReservation.location_id
        )
        return await paginate(self.session, statement, query)

    async def get(self, reservation_id: uuid.UUID, *, lock: bool = False) -> StockReservation:
        mine = StockReservation.id == reservation_id
        return found(await self.reservations.one(mine, self.reached, lock=lock))

    async def create(
        self,
        payload: StockReservationCreate,
        registry: ModuleRegistry,
        configuration: Configuration,
    ) -> StockReservation:
        await self._check_source(payload, registry, configuration)
        numbers = [payload.serial_number] if payload.serial_number else []
        line = await read_place(
            self.session,
            self.access,
            product_id=payload.product_id,
            location_id=payload.location_id,
            quantity=payload.quantity,
            lot_number=payload.lot_number,
            serial_numbers=numbers,
        )
        ledger = StockLedger(self.session, self.organization_id)
        await ledger.open({line.product_id})
        tracked = TrackedItems(self.session, self.organization_id)
        await tracked.load([line])
        [item] = tracked.known(line, SerialStatus.IN_STOCK)
        await ledger.load([item], places([line]))
        ledger.bins.reserve(item, payload.location_id)
        reservation = StockReservation(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            product_id=item.product_id,
            location_id=payload.location_id,
            lot_id=item.lot_id,
            serial_id=item.serial_id,
            quantity=item.quantity,
            source_type=payload.source.type if payload.source else None,
            source_id=payload.source.id if payload.source else None,
            note=payload.note,
        )
        self.session.add(reservation)
        await ledger.bins.keep()
        await self.session.commit()
        return await self.get(reservation.id)

    async def release(self, reservation_id: uuid.UUID, version: int) -> StockReservation:
        """Frees what is left of it."""
        # The product first, and then the reservation: an issue takes them in this order.
        product_id = (await self.get(reservation_id)).product_id
        ledger = StockLedger(self.session, self.organization_id)
        await ledger.open({product_id})
        reservation = await self.get(reservation_id, lock=True)
        ensure_version(reservation.version, version)
        if reservation.status != ReservationStatus.ACTIVE:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        item, location_id = held_by(reservation), reservation.location_id
        await ledger.load([item], {location_id})
        ledger.bins.free(item, location_id)
        reservation.status = ReservationStatus.RELEASED
        await ledger.bins.keep()
        await self.session.commit()
        return await self.get(reservation_id)

    async def _check_source(
        self,
        payload: StockReservationCreate,
        registry: ModuleRegistry,
        configuration: Configuration,
    ) -> None:
        """It is for something: a record that the caller may take stock for, or what a note says."""
        if payload.source is None:
            if payload.note is None:
                detail = field_detail("note", FieldErrorCode.REQUIRED)
                raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
            return
        if not await self._uses(payload.source, registry, configuration):
            detail = field_detail("source", FieldErrorCode.INVALID_REFERENCE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])

    async def _uses(
        self, named: StockSourceRef, registry: ModuleRegistry, configuration: Configuration
    ) -> bool:
        """A module that is off has no records to keep stock for."""
        source = registry.stock_sources.sources.get(named.type)
        if source is None or not configuration.module_enabled(source.module_id):
            return False
        return await source.uses(self.session, self.access, named.id)
