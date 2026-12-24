"""The points where a product is ordered again, for each warehouse (D-163)."""

import uuid
from decimal import Decimal
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.inventory.enums import ProductKind
from app.modules.inventory.models import Product, ReorderRule, UnitOfMeasure, Warehouse
from app.modules.inventory.repositories.reach import StockReach
from app.modules.inventory.repositories.reorder import due
from app.modules.inventory.schemas.reorder import ReorderRuleCreate, ReorderRuleUpdate
from app.modules.inventory.services.lines import LineChecks
from app.modules.inventory.services.operations import check_warehouse
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import apply, found, merged
from app.shared.services.rounding import rounded
from app.shared.services.versioning import ensure_version

QUANTITIES: Final = ("minimum_quantity", "reorder_point", "reorder_quantity")
ONE_EACH: Final = {"uq_reorder_rules_organization_id_product_id_warehouse_id": "product_id"}


class ReorderRules:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.rules = RecordRepository(session, ReorderRule, access.organization_id)
        self.reached = StockReach(access.scope).in_warehouse(ReorderRule.warehouse_id)

    async def page(self, query: ListQuery, *, only_due: bool = False) -> Page[ReorderRule]:
        # Joined for the order, and for what is due.
        statement = (
            self.rules.scoped(self.reached, *(due() if only_due else ()))
            .join(Product, Product.id == ReorderRule.product_id)
            .join(Warehouse, Warehouse.id == ReorderRule.warehouse_id)
        )
        return await paginate(self.session, statement, query)

    async def get(self, rule_id: uuid.UUID, *, lock: bool = False) -> ReorderRule:
        return found(await self.rules.one(ReorderRule.id == rule_id, self.reached, lock=lock))

    async def create(self, payload: ReorderRuleCreate) -> ReorderRule:
        await check_warehouse(
            self.session, self.access.scope, "warehouse_id", payload.warehouse_id, arrives=True
        )
        values = payload.model_dump()
        products = RecordRepository(self.session, Product, self.organization_id)
        shared = await products.among({payload.product_id}, share=True)
        await self._check(shared.get(payload.product_id), values)
        rule = ReorderRule(id=uuid.uuid7(), organization_id=self.organization_id, **values)
        async with guarded_write(self.session, ONE_EACH):
            self.session.add(rule)
        return await self._committed(rule.id)

    async def update(self, rule_id: uuid.UUID, payload: ReorderRuleUpdate) -> ReorderRule:
        rule = await self.get(rule_id, lock=True)
        ensure_version(rule.version, payload.version)
        changes = payload.changes()
        product = await self.session.get_one(Product, rule.product_id)
        await self._check(product, merged(rule, changes, *QUANTITIES), new=False)
        apply(rule, changes)
        return await self._committed(rule_id)

    async def delete(self, rule_id: uuid.UUID) -> None:
        await delete_unreferenced(self.session, await self.get(rule_id, lock=True))
        await self.session.commit()

    async def _check(
        self, product: Product | None, values: dict[str, Any], *, new: bool = True
    ) -> None:
        checks = LineChecks(self.session, self.organization_id)
        if new:
            checks.references.check("product_id", product)
        if product is not None and product.kind == ProductKind.SERVICE:
            checks.wrong("product_id", FieldErrorCode.INVALID_CHOICE, "service_not_stocked")
        if product is not None:
            unit = await self.session.get_one(UnitOfMeasure, product.unit_id)
            for name in QUANTITIES:
                quantity: Decimal | None = values[name]
                if quantity is not None and rounded(quantity, unit.decimal_places) != quantity:
                    checks.wrong(name, FieldErrorCode.INVALID_FORMAT, "too_fine")
        if values["reorder_point"] < values["minimum_quantity"]:
            checks.wrong("reorder_point", FieldErrorCode.OUT_OF_RANGE, "point_below_minimum")
        checks.references.raise_if_any()

    async def _committed(self, rule_id: uuid.UUID) -> ReorderRule:
        await self.session.commit()
        return await self.get(rule_id)
