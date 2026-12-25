"""Test support for the inventory module: one organization's catalogue, with records made directly
(D-161), as the services would leave them. Everything is synthetic."""

import uuid
from dataclasses import dataclass, field
from typing import Any, Final

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.tests.support import Person, Staff
from app.modules.inventory.enums import ProductKind
from app.modules.inventory.models import (
    Manufacturer,
    Product,
    ProductCategory,
    ProductSpecification,
    StorageLocation,
    UnitOfMeasure,
    Warehouse,
)
from app.modules.inventory.permissions import NEGATIVE_STOCK_FLAG, PERMISSIONS
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller, GrantTable

MODULES: Final = (
    *("users", "organizations", "employees", "access", "settings"),
    *("approvals", "notifications", "documents", "search", "inventory"),
)
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
PRODUCTS: Final = "/api/v1/products"
BY_BARCODE: Final = f"{PRODUCTS}/by-barcode"
CATEGORIES: Final = "/api/v1/product-categories"
MANUFACTURERS: Final = "/api/v1/manufacturers"
UNITS: Final = "/api/v1/units-of-measure"
WAREHOUSES: Final = "/api/v1/warehouses"
LOCATIONS: Final = "/api/v1/storage-locations"
OPERATIONS: Final = "/api/v1/stock-operations"
RECEIPTS: Final = "/api/v1/stock-receipts"
ISSUES: Final = "/api/v1/stock-issues"
TRANSFERS: Final = "/api/v1/stock-transfers"
RETURNS: Final = "/api/v1/stock-returns"
STOCK: Final = "/api/v1/stock"
MOVES: Final = "/api/v1/stock-moves"
LOTS: Final = "/api/v1/lots"
SERIALS: Final = "/api/v1/serial-numbers"
RESERVATIONS: Final = "/api/v1/stock-reservations"
ADJUSTMENTS: Final = "/api/v1/stock-adjustments"
EXCEPTIONS: Final = "/api/v1/negative-stock-exceptions"
COUNTS: Final = "/api/v1/inventory-counts"
REORDER_RULES: Final = "/api/v1/reorder-rules"


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 6 passes its gate, and the exception to negative
    stock until an organization turns it on."""
    for key in ("module.inventory", NEGATIVE_STOCK_FLAG.key):
        registry.feature_flags[key] = FeatureFlagDefinition(key, default=True)


@dataclass
class Stockroom:
    session: AsyncSession
    staff: Staff
    grants: GrantTable
    _sequence: int = field(default=0)

    @property
    def organization_id(self) -> uuid.UUID:
        return self.staff.records.organization_id

    async def person(self, **options: Any) -> Person:
        person = await self.staff.person(**options)
        await self.session.commit()
        return person

    def branch_caller(self, person: Person, branch_id: uuid.UUID, *codes: str) -> Caller:
        """The person as an API caller, holding the codes over one branch."""
        reach = Reach(branch_ids=frozenset({branch_id}))
        self.grants.grant(
            person.user_id, self.organization_id, *codes, scope=DataScope.BRANCH, reach=reach
        )
        return Caller(person.user_id, self.organization_id)

    def caller(self, person: Person, *codes: str, scope: DataScope | None = None) -> Caller:
        """The person as an API caller, holding the codes over the whole organization, or only
        over their own records in a narrower scope."""
        reach = None if scope is None else Reach(user_ids=frozenset({person.user_id}))
        scope = scope or DataScope.ORGANIZATION
        self.grants.grant(person.user_id, self.organization_id, *codes, scope=scope, reach=reach)
        return Caller(person.user_id, self.organization_id)

    def next(self) -> int:
        self._sequence += 1
        return self._sequence

    def ids(self) -> dict[str, uuid.UUID]:
        return {"id": uuid.uuid7(), "organization_id": self.organization_id}

    async def add(self, record: Any) -> uuid.UUID:
        self.session.add(record)
        await self.session.commit()
        record_id: uuid.UUID = record.id
        return record_id

    def _entry(self, values: dict[str, Any]) -> dict[str, Any]:
        number = self.next()
        return {"code": f"SYN-{number:03d}", "name_en": f"Synthetic entry {number:03d}"} | values

    async def unit(self, **values: Any) -> uuid.UUID:
        record = {"decimal_places": 0} | self._entry(values)
        return await self.add(UnitOfMeasure(**self.ids(), **record))

    async def manufacturer(self, **values: Any) -> uuid.UUID:
        return await self.add(Manufacturer(**self.ids(), **self._entry(values)))

    async def category(self, parent: uuid.UUID | None = None, **values: Any) -> uuid.UUID:
        ids, above = self.ids(), "/"
        if parent is not None:
            above = (await self.session.get_one(ProductCategory, parent)).path
        path = f"{above}{ids['id']}/"
        record = ProductCategory(**ids, parent_id=parent, path=path, **self._entry(values))
        return await self.add(record)

    async def product(self, **values: Any) -> uuid.UUID:
        number = self.next()
        defaults: dict[str, Any] = {
            "number": f"PRD-TEST-{number:03d}",
            "kind": ProductKind.EQUIPMENT,
            "name_en": f"Synthetic product {number:03d}",
        }
        if "category_id" not in values:
            defaults["category_id"] = await self.category()
        if "unit_id" not in values:
            defaults["unit_id"] = await self.unit()
        return await self.add(Product(**self.ids(), **(defaults | values)))

    async def unit_of(self, product_id: uuid.UUID) -> uuid.UUID:
        return (await self.session.get_one(Product, product_id)).unit_id

    async def specification(self, product_id: uuid.UUID, position: int, **values: Any) -> uuid.UUID:
        defaults = {"label_en": f"Synthetic label {position}", "text_value": "Synthetic"}
        record = ProductSpecification(
            **self.ids(), product_id=product_id, position=position, **(defaults | values)
        )
        return await self.add(record)

    async def branch(self) -> uuid.UUID:
        branches = self.staff.factories.branches
        branch = await branches.create(self.session, organization_id=self.organization_id)
        await self.session.commit()
        return branch.id

    async def warehouse(self, **values: Any) -> uuid.UUID:
        """Without a bin, in the organization's first branch."""
        defaults = {"branch_id": self.staff.records.branch_id}
        return await self.add(Warehouse(**self.ids(), **self._entry(defaults | values)))

    async def location(self, warehouse_id: uuid.UUID, **values: Any) -> uuid.UUID:
        record = self._entry({"warehouse_id": warehouse_id} | values)
        return await self.add(StorageLocation(**self.ids(), **record))

    async def body(self, **values: Any) -> dict[str, Any]:
        """A valid request for a new product, with a category and a unit of its own."""
        return {
            "kind": "equipment",
            "name_en": "Synthetic flow meter",
            "category_id": str(await self.category()),
            "unit_id": str(await self.unit()),
        } | values

    async def retire(self, product_id: uuid.UUID) -> None:
        """Out of use, as somebody deactivates it."""
        (await self.reload(Product, product_id)).status = "inactive"
        await self.session.commit()

    async def reload[RecordT](self, model: type[RecordT], record_id: uuid.UUID) -> RecordT:
        return await self.session.get_one(model, record_id, populate_existing=True)


async def listed(
    client: httpx.AsyncClient, caller: Caller, url: str = PRODUCTS, **params: Any
) -> list[uuid.UUID]:
    """The ids of a list, in its order."""
    response = await client.get(url, params=params, headers=caller.headers)
    assert response.status_code == 200, response.text
    return [uuid.UUID(item["id"]) for item in response.json()["items"]]
