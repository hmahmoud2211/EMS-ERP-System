"""Products (D-161): adding, changing, and deleting them.

A product is entered once: neither a barcode nor a manufacturer's part number is given to two. It
belongs to the whole organization, whichever branch keeps it in stock.
"""

import uuid
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.documents.interface import has_documents
from app.modules.inventory.enums import ProductKind, Tracking
from app.modules.inventory.exceptions import InventoryError, inventory_error
from app.modules.inventory.models import (
    PRODUCT,
    Manufacturer,
    Product,
    ProductCategory,
    StockMove,
    UnitOfMeasure,
)
from app.modules.inventory.schemas.products import ProductCreate, ProductUpdate
from app.modules.inventory.services.numbers import next_product_number
from app.modules.inventory.services.specifications import check_specifications, keep_specifications
from app.modules.organizations.interface import RecordStatus
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import (
    ReferenceCheck,
    apply,
    change_status,
    ensure_named,
    found,
    merged,
    organization_wide_scope,
)
from app.shared.services.versioning import ensure_version

NAMES: Final = ("name_en", "name_ar")
CONSTRAINTS: Final = {
    "uq_products_organization_id_barcode": "barcode",
    "uq_products_organization_id_manufacturer_id_part_number": "part_number",
}
REFERENCES: Final[Mapping[str, type[Any]]] = {
    "category_id": ProductCategory,
    "unit_id": UnitOfMeasure,
    "manufacturer_id": Manufacturer,
}


class ProductService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.products = RecordRepository(session, Product, access.organization_id)

    async def page(self, query: ListQuery) -> Page[Product]:
        return await self.products.page(query)

    async def get(self, product_id: uuid.UUID) -> Product:
        return found(await self.products.get(product_id))

    async def by_barcode(self, barcode: str) -> Product:
        """Also one out of use: whoever scans it is told so."""
        return found(await self.products.one(Product.barcode == barcode))

    async def create(self, payload: ProductCreate) -> Product:
        product = await self.add(payload)
        return await self._committed(product.id)

    async def add(self, payload: ProductCreate) -> Product:
        """In the caller's transaction."""
        organization_wide_scope(self.access)
        values = payload.model_dump(exclude={"specifications"})
        ensure_named(values, *NAMES)
        check_specifications(payload.specifications)
        await self._check_references(values)
        await self._check_tracking(values)
        product = Product(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_product_number(self.session, self.organization_id),
            status=RecordStatus.ACTIVE,
            **values,
        )
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(product)
            await self.session.flush()
            await keep_specifications(self.session, product, payload.specifications)
        return product

    async def update(self, product_id: uuid.UUID, payload: ProductUpdate) -> Product:
        product = await self._to_change(product_id)
        ensure_version(product.version, payload.version)
        changes = payload.changes()
        changes.pop("specifications", None)
        ensure_named(merged(product, changes, *NAMES), *NAMES)
        if payload.specifications is not None:
            check_specifications(payload.specifications)
        await self._check_references(
            {name: value for name, value in changes.items() if value != getattr(product, name)}
        )
        await self._check_tracking(merged(product, changes, "kind", "tracking", "unit_id"))
        await self._check_moved(product, changes)
        async with guarded_write(self.session, CONSTRAINTS):
            apply(product, changes)
            if payload.specifications is not None:
                await keep_specifications(self.session, product, payload.specifications)
                # They are rows of their own: this counts as a change of the product.
                product.updated_at = datetime.now(UTC)
        return await self._committed(product_id)

    async def set_status(
        self, product_id: uuid.UUID, status: RecordStatus, version: int
    ) -> Product:
        product = await self._to_change(product_id)
        change_status(product, status, version)
        return await self._committed(product_id)

    async def delete(self, product_id: uuid.UUID) -> None:
        """One entered by mistake, with its specifications. `409` once anything refers to it, or
        documents are linked to it: deactivate it then."""
        product = await self._to_change(product_id)
        if await has_documents(self.session, self.organization_id, PRODUCT, product_id):
            raise AppError(ErrorCode.RECORD_IN_USE)
        await delete_unreferenced(self.session, product)
        await self.session.commit()

    async def _to_change(self, product_id: uuid.UUID) -> Product:
        organization_wide_scope(self.access)
        return found(await self.products.get(product_id, lock=True))

    async def _check_references(self, values: Mapping[str, Any]) -> None:
        """In use, and kept so until this transaction ends."""
        references = ReferenceCheck()
        for field, model in REFERENCES.items():
            record_id = values.get(field)
            if record_id is None:
                continue
            records: RecordRepository[Any] = RecordRepository(
                self.session, model, self.organization_id
            )
            references.check(field, (await records.among({record_id}, share=True)).get(record_id))
        references.raise_if_any()

    async def _check_tracking(self, values: Mapping[str, Any]) -> None:
        tracking = values["tracking"]
        if tracking == Tracking.NONE:
            return
        if values["kind"] == ProductKind.SERVICE:
            detail = field_detail("tracking", FieldErrorCode.INVALID_CHOICE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if tracking == Tracking.SERIAL:
            units = RecordRepository(self.session, UnitOfMeasure, self.organization_id)
            if found(await units.get(values["unit_id"])).decimal_places > 0:
                raise inventory_error(InventoryError.SERIAL_NEEDS_WHOLE_UNIT)

    async def _check_moved(self, product: Product, changes: Mapping[str, Any]) -> None:
        """The ledger counts it in its unit, and by its tracking, for good (D-162). A move holds
        the product meanwhile, so neither changes under it."""
        after = merged(product, changes, "kind", "tracking", "unit_id")
        becomes_service = after["kind"] == ProductKind.SERVICE != product.kind
        if (
            becomes_service
            or after["tracking"] != product.tracking
            or after["unit_id"] != product.unit_id
        ) and await RecordRepository(self.session, StockMove, self.organization_id).any(
            StockMove.product_id == product.id
        ):
            raise inventory_error(InventoryError.PRODUCT_HAS_MOVED)

    async def _committed(self, product_id: uuid.UUID) -> Product:
        await self.session.commit()
        return await self.get(product_id)
