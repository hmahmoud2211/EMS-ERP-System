"""Warehouses and their bins (D-162). A branch's grant sets up the branch's own.

Neither goes out of use while something is in it. Moves hold the warehouse and the bin they use
until they end, so nothing arrives while one is taken out of use.
"""

import uuid
from collections.abc import Mapping
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.core.permissions import AccessContext
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import StorageLocation, Warehouse
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.repositories.stock import StockRepository
from app.modules.inventory.schemas.warehouses import (
    StorageLocationCreate,
    StorageLocationUpdate,
    WarehouseCreate,
    WarehouseUpdate,
)
from app.modules.organizations.interface import Branch, RecordStatus, find
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import (
    ACTIVE,
    ReferenceCheck,
    apply,
    change_status,
    ensure_named,
    found,
    merged,
)
from app.shared.services.usage import lock_usage
from app.shared.services.versioning import ensure_version

NAMES: Final = ("name_en", "name_ar")
# So that a small warehouse needs no thought about bins.
FIRST_BIN: Final = {"code": "MAIN", "name_en": "Main", "name_ar": "الرئيسي"}


class _Places[PlaceT: (Warehouse, StorageLocation)]:
    """What a warehouse and a bin have in common: a code, names, and a status."""

    model: type[PlaceT]
    constraints: Mapping[str, str]

    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.reach = StockReach(access.scope)
        self.records: RecordRepository[PlaceT] = RecordRepository(
            session, self.model, access.organization_id
        )

    async def page(self, query: ListQuery) -> Page[PlaceT]:
        return await paginate(self.session, self.records.scoped(self._reached()), query)

    async def get(self, record_id: uuid.UUID, *, lock: bool = False) -> PlaceT:
        found_one = await self.records.one(self.model.id == record_id, self._reached(), lock=lock)
        return found(found_one)

    async def set_status(self, record_id: uuid.UUID, status: str, version: int) -> PlaceT:
        record = await self.get(record_id, lock=True)
        blocker = await (self._to_open(record) if status == ACTIVE else self._to_close(record))
        change_status(record, status, version, blocker)
        return await self._committed(record.id)

    async def delete(self, record_id: uuid.UUID) -> None:
        """One set up by mistake: `409` once anything was moved through it."""
        await delete_unreferenced(self.session, await self.get(record_id, lock=True))
        await self.session.commit()

    async def _change(
        self, record_id: uuid.UUID, payload: WarehouseUpdate | StorageLocationUpdate
    ) -> PlaceT:
        record = await self.get(record_id, lock=True)
        ensure_version(record.version, payload.version)
        changes = payload.changes()
        self._check(merged(record, changes, *NAMES))
        async with guarded_write(self.session, self.constraints):
            apply(record, changes)
        return await self._committed(record.id)

    def _reached(self) -> Any:
        raise NotImplementedError

    def _check(self, names: Mapping[str, Any]) -> None:
        """Whether it may be called so."""

    async def _to_open(self, record: PlaceT) -> AppError | None:
        """What stands in the way of using it again."""
        return None

    async def _to_close(self, record: PlaceT) -> AppError | None:
        raise NotImplementedError

    async def _holds_stock(self, condition: Any) -> AppError | None:
        holds = await StockRepository(self.session, self.organization_id).holds_stock(condition)
        return inventory_error(InventoryError.HOLDS_STOCK) if holds else None

    async def _committed(self, record_id: uuid.UUID) -> PlaceT:
        await self.session.commit()
        return await self.get(record_id)


class WarehouseService(_Places[Warehouse]):
    model = Warehouse
    constraints: Mapping[str, str] = {"uq_warehouses_organization_id_code": "code"}

    async def create(self, payload: WarehouseCreate) -> Warehouse:
        values = payload.model_dump()
        self._check(values)
        await lock_usage(self.session, self.organization_id)
        references = ReferenceCheck()
        # Of the caller's reach: another branch isn't theirs to open a warehouse in.
        branch = await find(self.session, self.access.scope, Branch, payload.branch_id)
        references.check("branch_id", branch)
        references.raise_if_any()
        warehouse = Warehouse(id=uuid.uuid7(), organization_id=self.organization_id, **values)
        async with guarded_write(self.session, self.constraints):
            self.session.add(warehouse)
            await self.session.flush()  # Before its bin, which refers to it.
            self.session.add(
                StorageLocation(
                    id=uuid.uuid7(),
                    organization_id=self.organization_id,
                    warehouse_id=warehouse.id,
                    **FIRST_BIN,
                )
            )
        return await self._committed(warehouse.id)

    async def update(self, warehouse_id: uuid.UUID, payload: WarehouseUpdate) -> Warehouse:
        return await self._change(warehouse_id, payload)

    def _reached(self) -> Any:
        return self.reach.warehouses()

    def _check(self, names: Mapping[str, Any]) -> None:
        ensure_named(names, *NAMES)

    async def _to_open(self, record: Warehouse) -> AppError | None:
        await lock_usage(self.session, self.organization_id)
        branch = await find(self.session, self.access.scope, Branch, record.branch_id)
        if found(branch).status == RecordStatus.ACTIVE:
            return None
        return inventory_error(InventoryError.BRANCH_INACTIVE)

    async def _to_close(self, record: Warehouse) -> AppError | None:
        return await self._holds_stock(StorageLocation.warehouse_id == record.id)


class StorageLocationService(_Places[StorageLocation]):
    model = StorageLocation
    constraints: Mapping[str, str] = {
        "uq_storage_locations_organization_id_warehouse_id_code": "code"
    }

    async def create(self, payload: StorageLocationCreate) -> StorageLocation:
        warehouses = RecordRepository(self.session, Warehouse, self.organization_id)
        references = ReferenceCheck()
        warehouse = await warehouses.one(
            Warehouse.id == payload.warehouse_id, self.reach.warehouses(), lock=True
        )
        references.check("warehouse_id", warehouse)
        references.raise_if_any()
        location = StorageLocation(
            id=uuid.uuid7(), organization_id=self.organization_id, **payload.model_dump()
        )
        async with guarded_write(self.session, self.constraints):
            self.session.add(location)
        return await self._committed(location.id)

    async def update(
        self, location_id: uuid.UUID, payload: StorageLocationUpdate
    ) -> StorageLocation:
        return await self._change(location_id, payload)

    def _reached(self) -> Any:
        return self.reach.in_warehouse(StorageLocation.warehouse_id)

    async def _to_close(self, record: StorageLocation) -> AppError | None:
        return await self._holds_stock(StorageLocation.id == record.id)
