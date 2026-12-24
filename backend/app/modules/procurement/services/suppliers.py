"""Suppliers (D-166): adding, changing, and deleting them, and the approved list.

A supplier is entered once. One with the tax number of another is refused, and so is one with its
name, until the caller says that they are two. The ledger knows each supplier as a partner, which
follows its name and status (D-095).
"""

import uuid
from collections.abc import Collection
from datetime import UTC, datetime
from typing import Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.documents.interface import has_documents
from app.modules.finance.interface import PartnerKind, SourceRef, keep_partner
from app.modules.organizations.interface import RecordStatus
from app.modules.procurement.enums import SupplierApproval
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    SUPPLIER,
    Supplier,
    SupplierCategory,
    SupplierCategoryLink,
)
from app.modules.procurement.schemas.suppliers import SupplierCreate, SupplierUpdate
from app.modules.procurement.services.desk import SupplierDesk
from app.modules.procurement.services.numbers import next_supplier_number
from app.shared.repositories.records import RecordRepository
from app.shared.services.currencies import check_currency
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.locks import lock_for_transaction
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import (
    ReferenceCheck,
    apply,
    change_status,
    ensure_named,
    found,
    merged,
    organization_wide_scope,
)

NAMES: Final = ("name_en", "name_ar")
CONSTRAINTS: Final = {
    "uq_suppliers_organization_id_tax_registration_no": "tax_registration_no",
    "fk_suppliers_country_code_countries": "country_code",
}


class SupplierService:
    def __init__(self, desk: SupplierDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.suppliers = desk.suppliers
        self.organization_id = desk.organization_id
        self.links = RecordRepository(desk.session, SupplierCategoryLink, desk.organization_id)

    async def page(self, query: ListQuery, category_id: uuid.UUID | None) -> Page[Supplier]:
        within = [] if category_id is None else [self.suppliers.in_category(category_id)]
        return await paginate(self.session, self.suppliers.scoped(*within), query)

    async def create(self, payload: SupplierCreate) -> Supplier:
        supplier = await self.add(payload)
        return await self._committed(supplier.id)

    async def add(self, payload: SupplierCreate) -> Supplier:
        """In the caller's transaction."""
        organization_wide_scope(self.desk.access)
        values = payload.model_dump(exclude={"allow_same_name", "category_ids"})
        ensure_named(values, *NAMES)
        await check_currency(self.session, payload.currency_code)
        if not payload.allow_same_name:
            await self._check_names([payload.name_en, payload.name_ar])
        supplier = Supplier(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            number=await next_supplier_number(self.session, self.organization_id),
            status=RecordStatus.ACTIVE,
            **values,
        )
        await self._follow_in_ledger(supplier)
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(supplier)
        await self._sort_into(supplier.id, payload.category_ids)
        return supplier

    async def update(self, supplier_id: uuid.UUID, payload: SupplierUpdate) -> Supplier:
        supplier = await self.desk.to_change(supplier_id, payload.version)
        changes = payload.changes()
        changes.pop("allow_same_name", None)
        category_ids = changes.pop("category_ids", None)
        ensure_named(merged(supplier, changes, *NAMES), *NAMES)
        if not payload.allow_same_name:
            old = {supplier.name_en, supplier.name_ar}
            renamed = [changes.get(name) for name in NAMES]
            await self._check_names([name for name in renamed if name not in old], supplier_id)
        if changes.get("currency_code", supplier.currency_code) != supplier.currency_code:
            await check_currency(self.session, changes["currency_code"])
        async with guarded_write(self.session, CONSTRAINTS):
            apply(supplier, changes)
            await self._follow_in_ledger(supplier)
        if category_ids is not None and await self._sort_into(supplier_id, category_ids):
            # A change to its categories alone moves its version on too.
            supplier.updated_at = datetime.now(UTC)
        return await self._committed(supplier_id)

    async def set_status(
        self, supplier_id: uuid.UUID, status: RecordStatus, version: int
    ) -> Supplier:
        """Out of use, it stays where it is named and isn't newly chosen."""
        supplier = await self.desk.to_change(supplier_id)
        change_status(supplier, status, version)
        await self._follow_in_ledger(supplier)
        return await self._committed(supplier_id)

    async def decide(
        self, supplier_id: uuid.UUID, approval: SupplierApproval, version: int, note: str | None
    ) -> Supplier:
        """Puts it on the approved list, or takes it off."""
        supplier = await self.desk.to_change(supplier_id, version)
        if supplier.approval_status == approval:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        if approval is SupplierApproval.APPROVED and supplier.status != RecordStatus.ACTIVE:
            raise procurement_error(ProcurementError.SUPPLIER_INACTIVE)
        supplier.approval_status = approval
        supplier.approval_decided_at = datetime.now(UTC)
        supplier.approval_decided_by_id = self.desk.user_id
        supplier.approval_note = note
        return await self._committed(supplier_id)

    async def delete(self, supplier_id: uuid.UUID) -> None:
        """With its contacts, prices, and evaluations. `409` once anything else names it, it has a
        bank account, or documents are linked to it: deactivate it then. The ledger keeps its
        partner, out of use."""
        supplier = await self.desk.to_change(supplier_id)
        if await has_documents(self.session, self.organization_id, SUPPLIER, supplier_id):
            raise AppError(ErrorCode.RECORD_IN_USE)
        await self._follow_in_ledger(supplier, in_use=False)
        await delete_unreferenced(self.session, supplier)
        await self.session.commit()

    async def _check_names(
        self, names: list[str | None], supplier_id: uuid.UUID | None = None
    ) -> None:
        """Two people who enter the same supplier at once take turns."""
        given = [name for name in names if name is not None]
        if not given:
            return
        await lock_for_transaction(self.session, f"{SUPPLIER}.name", self.organization_id)
        number = await self.suppliers.number_of(given, but=supplier_id)
        if number is not None:
            detail = field_detail("name", FieldErrorCode.NOT_UNIQUE, {"number": number})
            raise procurement_error(ProcurementError.SUPPLIER_EXISTS, detail)

    async def _sort_into(self, supplier_id: uuid.UUID, category_ids: Collection[uuid.UUID]) -> bool:
        """Whether its categories changed. One out of use stays, and can't be newly chosen."""
        wanted = set(category_ids)
        links = await self.links.all(SupplierCategoryLink.supplier_id == supplier_id)
        known = {link.category_id for link in links}
        added = wanted - known
        categories = await RecordRepository(
            self.session, SupplierCategory, self.organization_id
        ).among(added, share=True)
        references = ReferenceCheck()
        for position, category_id in enumerate(category_ids):
            if category_id in added:
                references.check(f"category_ids.{position}", categories.get(category_id))
        references.raise_if_any()
        for link in links:
            if link.category_id not in wanted:
                await self.session.delete(link)
        self.session.add_all(
            SupplierCategoryLink(
                id=uuid.uuid7(),
                organization_id=self.organization_id,
                supplier_id=supplier_id,
                category_id=category_id,
            )
            for category_id in added
        )
        await self.session.flush()
        return wanted != known

    async def _follow_in_ledger(self, supplier: Supplier, *, in_use: bool = True) -> None:
        supplier.finance_partner_id = await keep_partner(
            self.session,
            self.organization_id,
            PartnerKind.SUPPLIER,
            SourceRef(SUPPLIER, supplier.id),
            name_en=supplier.name_en,
            name_ar=supplier.name_ar,
            is_active=in_use and supplier.status == RecordStatus.ACTIVE,
        )

    async def _committed(self, supplier_id: uuid.UUID) -> Supplier:
        await self.session.commit()
        return found(await self.suppliers.get(supplier_id))
