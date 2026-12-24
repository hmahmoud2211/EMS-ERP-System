"""Queries for suppliers. Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Collection
from decimal import Decimal

from sqlalchemy import ColumnElement, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.procurement.models import (
    Supplier,
    SupplierCategory,
    SupplierCategoryLink,
    SupplierContact,
    SupplierEvaluation,
)
from app.modules.procurement.models.suppliers import SCORES
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import normalized


class SupplierRepository(RecordRepository[Supplier]):
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        super().__init__(session, Supplier, organization_id)

    def in_category(self, category_id: uuid.UUID) -> ColumnElement[bool]:
        links = select(SupplierCategoryLink.supplier_id).where(
            SupplierCategoryLink.organization_id == self.organization_id,
            SupplierCategoryLink.category_id == category_id,
        )
        return Supplier.id.in_(links)

    async def number_of(self, names: list[str], *, but: uuid.UUID | None = None) -> str | None:
        """The number of a supplier with one of the names, in either language, as a search would
        match them. `but` is the one that is being renamed."""
        same = [
            normalized(column) == normalized(name)
            for column in (Supplier.name_en, Supplier.name_ar)
            for name in names
        ]
        statement = (
            select(Supplier.number)
            .where(Supplier.organization_id == self.organization_id, or_(*same))
            .order_by(Supplier.id)
            .limit(1)
        )
        if but is not None:
            statement = statement.where(Supplier.id != but)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def categories_of(
        self, supplier_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, list[SupplierCategory]]:
        """Each supplier's, by their codes."""
        statement = (
            select(SupplierCategoryLink.supplier_id, SupplierCategory)
            .join(SupplierCategory, SupplierCategory.id == SupplierCategoryLink.category_id)
            .where(
                SupplierCategoryLink.organization_id == self.organization_id,
                SupplierCategoryLink.supplier_id.in_(supplier_ids),
            )
            .order_by(SupplierCategory.code)
        )
        by_supplier: dict[uuid.UUID, list[SupplierCategory]] = {each: [] for each in supplier_ids}
        for supplier_id, category in await self.session.execute(statement):
            by_supplier[supplier_id].append(category)
        return by_supplier

    async def primary_contact(self, supplier_id: uuid.UUID) -> SupplierContact | None:
        contacts = RecordRepository(self.session, SupplierContact, self.organization_id)
        return await contacts.one(
            SupplierContact.supplier_id == supplier_id, SupplierContact.is_primary
        )

    async def performances(
        self, supplier_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, tuple[dict[str, Decimal], int]]:
        """The average of each score, and how many evaluations there are, of those with any."""
        averages = [func.avg(getattr(SupplierEvaluation, score)) for score in SCORES]
        statement = (
            select(SupplierEvaluation.supplier_id, func.count(), *averages)
            .where(
                SupplierEvaluation.organization_id == self.organization_id,
                SupplierEvaluation.supplier_id.in_(supplier_ids),
            )
            .group_by(SupplierEvaluation.supplier_id)
        )
        return {
            supplier_id: (dict(zip(SCORES, scores, strict=True)), count)
            for supplier_id, count, *scores in await self.session.execute(statement)
        }
