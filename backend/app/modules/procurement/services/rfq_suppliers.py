"""The suppliers that a request for quotation asks (D-168). More may be asked while it is sent. One
that was asked then stays, and may decline."""

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime

from app.core.exceptions import FieldErrorCode
from app.modules.procurement.enums import RfqStatus, SupplierApproval
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    Rfq,
    RfqSupplier,
    Supplier,
    SupplierContact,
    SupplierQuotation,
)
from app.modules.procurement.schemas.rfqs import MAX_RFQ_SUPPLIERS, RfqDecline, RfqSupplierWrite
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.rfq_desk import RfqDesk
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck, found


class RfqSuppliers:
    def __init__(self, desk: RfqDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def add(self, rfq_id: uuid.UUID, payload: RfqSupplierWrite) -> Rfq:
        rfq = await self.desk.to_change(rfq_id)
        if rfq.status not in {RfqStatus.DRAFT, RfqStatus.SENT}:
            raise procurement_error(ProcurementError.RFQ_LOCKED)
        asked = await self.desk.asked_of(rfq_id)
        if payload.supplier_id in {each.supplier_id for each in asked}:
            raise procurement_error(ProcurementError.SUPPLIER_ASKED)
        if len(asked) >= MAX_RFQ_SUPPLIERS:
            raise procurement_error(ProcurementError.LIST_FULL)
        await self.ask(rfq, [payload])
        return await self._committed(rfq)

    async def remove(self, rfq_id: uuid.UUID, asked_id: uuid.UUID) -> None:
        """From a draft."""
        rfq = await self.desk.to_change(rfq_id)
        asked = await self._one(rfq_id, asked_id)
        if rfq.status != RfqStatus.DRAFT:
            raise procurement_error(ProcurementError.RFQ_LOCKED)
        await self.session.delete(asked)
        await self._committed(rfq)

    async def decline(self, rfq_id: uuid.UUID, asked_id: uuid.UUID, payload: RfqDecline) -> Rfq:
        """The supplier won't quote. Writing down a quotation of theirs after all undoes it."""
        rfq = await self.desk.to_change(rfq_id)
        asked = await self._one(rfq_id, asked_id)
        if rfq.status != RfqStatus.SENT:
            raise procurement_error(ProcurementError.RFQ_LOCKED)
        if await self.desk.quotations.any(
            SupplierQuotation.rfq_id == rfq_id, SupplierQuotation.supplier_id == asked.supplier_id
        ):
            raise procurement_error(ProcurementError.QUOTATION_EXISTS)
        asked.declined_at, asked.decline_note = datetime.now(UTC), payload.note
        return await self._committed(rfq)

    async def ask(self, rfq: Rfq, wanted: Sequence[RfqSupplierWrite], prefix: str = "") -> None:
        """With the request for quotation locked, or new. `prefix` names a supplier's place in the
        request."""
        suppliers = await self.desk.suppliers.among({each.supplier_id for each in wanted})
        contacts = await RecordRepository(
            self.session, SupplierContact, self.desk.organization_id
        ).among({each.contact_id for each in wanted if each.contact_id})
        references = ReferenceCheck()
        for index, each in enumerate(wanted):
            references.check(f"{prefix.format(index)}supplier_id", suppliers.get(each.supplier_id))
        references.raise_if_any()
        seen: set[uuid.UUID] = set()
        for index, each in enumerate(wanted):
            field = prefix.format(index)
            if each.supplier_id in seen:
                raise invalid(f"{field}supplier_id", FieldErrorCode.NOT_UNIQUE)
            seen.add(each.supplier_id)
            contact = contacts.get(each.contact_id) if each.contact_id else None
            if each.contact_id and (contact is None or contact.supplier_id != each.supplier_id):
                raise invalid(f"{field}contact_id")
            if contact is not None and not contact.active:
                raise invalid(f"{field}contact_id", FieldErrorCode.INACTIVE_REFERENCE)
        for supplier in suppliers.values():
            ensure_not_refused(supplier)
        self.session.add_all(
            RfqSupplier(
                id=uuid.uuid7(),
                organization_id=rfq.organization_id,
                rfq_id=rfq.id,
                **each.model_dump(),
            )
            for each in wanted
        )

    async def check_all(self, rfq: Rfq) -> None:
        """Before it is sent: there is somebody to ask, and each may still be asked."""
        asked = await self.desk.asked_of(rfq.id)
        if not asked:
            raise procurement_error(ProcurementError.RFQ_WITHOUT_SUPPLIERS)
        suppliers = await self.desk.suppliers.among({each.supplier_id for each in asked})
        for supplier in suppliers.values():
            ensure_usable(supplier)

    async def _one(self, rfq_id: uuid.UUID, asked_id: uuid.UUID) -> RfqSupplier:
        return found(
            await self.desk.asked.one(RfqSupplier.id == asked_id, RfqSupplier.rfq_id == rfq_id)
        )

    async def _committed(self, rfq: Rfq) -> Rfq:
        rfq.updated_at = datetime.now(UTC)
        return await self.desk.committed(rfq)


def ensure_not_refused(supplier: Supplier) -> None:
    if supplier.approval_status == SupplierApproval.REFUSED:
        raise procurement_error(ProcurementError.SUPPLIER_REFUSED)


def ensure_usable(supplier: Supplier) -> None:
    if supplier.status != "active":
        raise procurement_error(ProcurementError.SUPPLIER_INACTIVE)
    ensure_not_refused(supplier)
