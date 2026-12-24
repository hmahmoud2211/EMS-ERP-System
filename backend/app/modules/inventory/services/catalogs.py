"""Units of measure, manufacturers, and the tree of product categories (D-161)."""

import uuid
from collections.abc import Mapping
from typing import Any, ClassVar, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Member
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import Manufacturer, ProductCategory, UnitOfMeasure
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.base import RequestSchema
from app.shared.services.catalogs import CatalogService
from app.shared.services.integrity import guarded_write
from app.shared.services.locks import lock_for_transaction
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import (
    ACTIVE,
    INACTIVE,
    ReferenceCheck,
    apply,
    change_status,
    found,
)
from app.shared.services.tree import is_within, move_subtree, path_under

_CATEGORIES_LOCK: Final = "inventory.product_categories"


class UnitService(CatalogService[UnitOfMeasure]):
    model = UnitOfMeasure
    constraints: ClassVar[Mapping[str, str]] = {"uq_units_of_measure_organization_id_code": "code"}


class UnitReader:
    """The units, for any member of the organization (D-172)."""

    def __init__(self, session: AsyncSession, member: Member) -> None:
        self.units = RecordRepository(session, UnitOfMeasure, member.organization_id)

    async def page(self, query: ListQuery) -> Page[UnitOfMeasure]:
        return await self.units.page(query)

    async def get(self, unit_id: uuid.UUID) -> UnitOfMeasure:
        return found(await self.units.get(unit_id))


class ManufacturerService(CatalogService[Manufacturer]):
    model = Manufacturer
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_manufacturers_organization_id_code": "code",
        "fk_manufacturers_country_code_countries": "country_code",
    }


class ProductCategoryService(CatalogService[ProductCategory]):
    """Changes run one at a time: the tree's rules depend on several rows at once."""

    model = ProductCategory
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_product_categories_organization_id_code": "code"
    }

    async def create(self, payload: RequestSchema) -> ProductCategory:
        await self._one_at_a_time()
        return await super().create(payload)

    async def activate(self, record_id: uuid.UUID, version: int) -> ProductCategory:
        category = await self._to_change(record_id)
        blocker = None
        if category.parent_id is not None:
            parent = await self.get(category.parent_id)
            if parent.status != ACTIVE:
                blocker = inventory_error(InventoryError.PARENT_INACTIVE)
        change_status(category, ACTIVE, version, blocker)
        return await self._committed(category)

    async def deactivate(self, record_id: uuid.UUID, version: int) -> ProductCategory:
        category = await self._to_change(record_id)
        blocker = None
        if await self.records.any(
            ProductCategory.parent_id == record_id, ProductCategory.status == ACTIVE
        ):
            blocker = inventory_error(InventoryError.ACTIVE_DEPENDENTS)
        change_status(category, INACTIVE, version, blocker)
        return await self._committed(category)

    async def _write(self, record: ProductCategory, changes: Mapping[str, Any]) -> None:
        old_path: str | None = record.path
        values = dict(changes)
        moved = "parent_id" in changes and changes["parent_id"] != record.parent_id
        if old_path is None or moved:
            parent = await self._parent(changes["parent_id"])
            if old_path is not None and parent is not None and is_within(parent, record):
                raise inventory_error(InventoryError.HIERARCHY_CYCLE)
            values["path"] = path_under(parent, record.id)
        async with guarded_write(self.session, self.constraints):
            apply(record, values)
            self.session.add(record)
            if old_path is not None and moved:
                organization_id, path = record.organization_id, values["path"]
                await move_subtree(self.session, ProductCategory, organization_id, old_path, path)

    async def _parent(self, parent_id: uuid.UUID | None) -> ProductCategory | None:
        if parent_id is None:
            return None
        references = ReferenceCheck()
        parent = references.check("parent_id", await self.records.get(parent_id))
        references.raise_if_any()
        return parent

    async def _to_change(self, record_id: uuid.UUID) -> Any:
        await self._one_at_a_time()
        return await super()._to_change(record_id)

    async def _one_at_a_time(self) -> None:
        await lock_for_transaction(self.session, _CATEGORIES_LOCK, self.access.organization_id)
