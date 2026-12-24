"""What suppliers ask for the products of the catalogue (D-166).

A product has one price of a supplier on a day, for one currency and from one quantity on: two that
overlap are refused, here and by the database, so nobody has to guess which one holds.
"""

import uuid
from collections.abc import Mapping
from datetime import date
from typing import Any

from sqlalchemy import ColumnElement, or_

from app.core.exceptions import FieldErrorCode
from app.modules.inventory.interface import check_product
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import SupplierPrice
from app.modules.procurement.schemas.prices import SupplierPriceCreate, SupplierPriceUpdate
from app.modules.procurement.services.desk import SupplierDesk, invalid
from app.shared.repositories.records import RecordRepository
from app.shared.services.currencies import check_currency
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import apply, found, organization_wide_scope
from app.shared.services.versioning import ensure_version


class PriceService:
    def __init__(self, desk: SupplierDesk) -> None:
        # Prices are read with an organization-wide grant too: they are confidential.
        organization_wide_scope(desk.access)
        self.desk = desk
        self.session = desk.session
        self.prices = RecordRepository(desk.session, SupplierPrice, desk.organization_id)

    async def page(self, query: ListQuery, valid_on: date | None) -> Page[SupplierPrice]:
        """`valid_on` leaves only those that hold on that day."""
        on_the_day = [] if valid_on is None else _holds_between(valid_on, valid_on)
        return await paginate(self.session, self.prices.scoped(*on_the_day), query)

    async def get(self, price_id: uuid.UUID) -> SupplierPrice:
        return found(await self.prices.get(price_id))

    async def create(self, payload: SupplierPriceCreate) -> SupplierPrice:
        await self.desk.named(payload.supplier_id)
        await check_product(
            self.session, self.desk.organization_id, "product_id", payload.product_id
        )
        await check_currency(self.session, payload.currency_code)
        price = SupplierPrice(id=uuid.uuid7(), organization_id=self.desk.organization_id)
        await self._write(price, payload.model_dump())
        return await self._committed(price.id)

    async def update(self, price_id: uuid.UUID, payload: SupplierPriceUpdate) -> SupplierPrice:
        price = await self._to_change(price_id)
        ensure_version(price.version, payload.version)
        await self._write(price, payload.changes())
        return await self._committed(price_id)

    async def delete(self, price_id: uuid.UUID) -> None:
        """One entered by mistake. End one that held, so it stays to be seen."""
        await self.session.delete(await self._to_change(price_id))
        await self.session.commit()

    async def _to_change(self, price_id: uuid.UUID) -> SupplierPrice:
        price = await self.get(price_id)
        await self.desk.to_change(price.supplier_id)
        return found(await self.prices.get(price_id, lock=True))

    async def _write(self, price: SupplierPrice, changes: Mapping[str, Any]) -> None:
        """With the supplier locked."""
        apply(price, changes)
        if price.valid_until is not None and price.valid_until < price.valid_from:
            raise invalid("valid_until", FieldErrorCode.OUT_OF_RANGE)
        with self.session.no_autoflush:
            overlaps = await self.prices.any(
                SupplierPrice.id != price.id,
                SupplierPrice.supplier_id == price.supplier_id,
                SupplierPrice.product_id == price.product_id,
                SupplierPrice.currency_code == price.currency_code,
                SupplierPrice.min_quantity == price.min_quantity,
                *_holds_between(price.valid_from, price.valid_until),
            )
        if overlaps:
            raise procurement_error(ProcurementError.PRICE_OVERLAPS)
        self.session.add(price)

    async def _committed(self, price_id: uuid.UUID) -> SupplierPrice:
        await self.session.commit()
        return await self.get(price_id)


def _holds_between(first: date, last: date | None) -> list[ColumnElement[bool]]:
    """On at least one of the days."""
    conditions = [or_(SupplierPrice.valid_until.is_(None), SupplierPrice.valid_until >= first)]
    if last is not None:
        conditions.append(SupplierPrice.valid_from <= last)
    return conditions
