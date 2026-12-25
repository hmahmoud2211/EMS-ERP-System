"""The people to talk to at a supplier (D-166). They are read with the supplier, and changed by
whoever may change it. It has one primary contact at most."""

import uuid
from collections.abc import Sequence
from typing import Final

from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import SupplierContact
from app.modules.procurement.schemas.contacts import SupplierContactCreate, SupplierContactUpdate
from app.modules.procurement.services.desk import SupplierDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.integrity import delete_unreferenced
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version

# Far more than anybody keeps for one supplier: one response carries them all.
MAX_CONTACTS: Final = 100


class SupplierContactService:
    def __init__(self, desk: SupplierDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.contacts = RecordRepository(desk.session, SupplierContact, desk.organization_id)

    async def of(self, supplier_id: uuid.UUID) -> Sequence[SupplierContact]:
        """The primary one first, and those who have left last."""
        await self.desk.to_read(supplier_id)
        return await self._of(supplier_id)

    async def create(
        self, supplier_id: uuid.UUID, payload: SupplierContactCreate
    ) -> SupplierContact:
        contact = await self.add(supplier_id, payload)
        await self.session.commit()
        return found(await self.contacts.get(contact.id))

    async def add(self, supplier_id: uuid.UUID, payload: SupplierContactCreate) -> SupplierContact:
        """In the caller's transaction."""
        await self.desk.to_change(supplier_id)
        if len(await self._of(supplier_id)) >= MAX_CONTACTS:
            raise procurement_error(ProcurementError.LIST_FULL)
        if payload.is_primary:
            await self._step_down(supplier_id)
        contact = SupplierContact(
            id=uuid.uuid7(),
            organization_id=self.desk.organization_id,
            supplier_id=supplier_id,
            **payload.model_dump(),
        )
        self.session.add(contact)
        await self.session.flush()
        return contact

    async def update(
        self, supplier_id: uuid.UUID, contact_id: uuid.UUID, payload: SupplierContactUpdate
    ) -> SupplierContact:
        contact = await self._to_change(supplier_id, contact_id)
        ensure_version(contact.version, payload.version)
        changes = payload.changes()
        if not changes.get("active", contact.active):
            changes["is_primary"] = False
        if changes.get("is_primary", False) and not contact.is_primary:
            await self._step_down(supplier_id)
        apply(contact, changes)
        await self.session.commit()
        return found(await self.contacts.get(contact_id))

    async def delete(self, supplier_id: uuid.UUID, contact_id: uuid.UUID) -> None:
        """`409` once anything names them: mark somebody who has left as inactive instead."""
        await delete_unreferenced(self.session, await self._to_change(supplier_id, contact_id))
        await self.session.commit()

    async def _of(self, supplier_id: uuid.UUID) -> Sequence[SupplierContact]:
        return await self.contacts.all(
            SupplierContact.supplier_id == supplier_id,
            order_by=(
                SupplierContact.active.desc(),
                SupplierContact.is_primary.desc(),
                SupplierContact.name,
                SupplierContact.id,
            ),
        )

    async def _to_change(self, supplier_id: uuid.UUID, contact_id: uuid.UUID) -> SupplierContact:
        await self.desk.to_change(supplier_id)
        of_supplier = SupplierContact.supplier_id == supplier_id
        return found(await self.contacts.one(SupplierContact.id == contact_id, of_supplier))

    async def _step_down(self, supplier_id: uuid.UUID) -> None:
        """Before another is the primary contact: the database allows one at a time."""
        primary = await self.desk.suppliers.primary_contact(supplier_id)
        if primary is not None:
            primary.is_primary = False
            await self.session.flush()
