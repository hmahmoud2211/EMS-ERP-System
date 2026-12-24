"""Requests for quotation (D-168, BUSINESS_WORKFLOWS B4): the lines of an approved purchase request
that suppliers are asked to quote for, and which suppliers. The system transmits nothing to them:
sending one says that whoever buys has asked."""

import uuid
from collections.abc import Collection, Sequence
from datetime import UTC, datetime

from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.documents.interface import has_documents
from app.modules.procurement.enums import RFQ_MACHINE, RfqStatus
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import RFQ, Rfq, RfqLine
from app.modules.procurement.schemas.rfqs import RfqCancel, RfqCreate, RfqSend, RfqUpdate
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.numbers import next_rfq_number
from app.modules.procurement.services.rfq_desk import RfqDesk, ensure_approved
from app.modules.procurement.services.rfq_suppliers import RfqSuppliers
from app.shared.services.records import apply


class Rfqs:
    def __init__(self, desk: RfqDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, payload: RfqCreate) -> Rfq:
        """A draft. The purchase request can't be cancelled in the meantime."""
        desk = self.desk
        request = await desk.requests.requests.get(payload.purchase_request_id, lock=True)
        if request is None:
            raise invalid("purchase_request_id")
        ensure_approved(request)
        rfq = Rfq(
            id=uuid.uuid7(),
            organization_id=desk.organization_id,
            number=await next_rfq_number(self.session, desk.organization_id),
            title=payload.title or request.title,
            purchase_request_id=request.id,
            notes=payload.notes,
            respond_by=payload.respond_by,
            status=RfqStatus.DRAFT,
        )
        self.session.add(rfq)
        await self.session.flush()
        await self._ask_for(rfq, payload.request_line_ids)
        await RfqSuppliers(desk).ask(rfq, payload.suppliers, "suppliers.{}.")
        return await desk.committed(rfq)

    async def update(self, rfq_id: uuid.UUID, payload: RfqUpdate) -> Rfq:
        rfq = await self.desk.to_change(rfq_id, payload.version)
        changes = payload.changes()
        line_ids = changes.pop("request_line_ids", None)
        only_the_day = line_ids is None and changes.keys() <= {"respond_by"}
        if rfq.status != RfqStatus.DRAFT and not (rfq.status == RfqStatus.SENT and only_the_day):
            raise procurement_error(ProcurementError.RFQ_LOCKED)
        apply(rfq, changes)
        if line_ids is not None:
            for line in await self.desk.lines.all(RfqLine.rfq_id == rfq_id):
                await self.session.delete(line)
            await self.session.flush()
            await self._ask_for(rfq, line_ids)
            # A change of its lines alone moves its version on too.
            rfq.updated_at = datetime.now(UTC)
        return await self.desk.committed(rfq)

    async def delete(self, rfq_id: uuid.UUID) -> None:
        """A draft. One that was sent is cancelled, so it stays to be seen."""
        rfq = await self.desk.to_change(rfq_id)
        if rfq.status != RfqStatus.DRAFT:
            raise procurement_error(ProcurementError.RFQ_LOCKED)
        if await has_documents(self.session, self.desk.organization_id, RFQ, rfq_id):
            raise AppError(ErrorCode.RECORD_IN_USE)
        await self.session.delete(rfq)
        await self.session.commit()

    async def send(self, rfq_id: uuid.UUID, payload: RfqSend) -> Rfq:
        rfq = await self.desk.to_change(rfq_id, payload.version)
        status = RFQ_MACHINE.target("send", rfq.status)
        await self.desk.check_still_wanted(rfq)
        now = datetime.now(UTC)
        if rfq.respond_by is not None and rfq.respond_by < now.date():
            raise invalid("respond_by", FieldErrorCode.OUT_OF_RANGE)
        await RfqSuppliers(self.desk).check_all(rfq)
        rfq.status, rfq.sent_at = status, now
        return await self.desk.committed(rfq)

    async def cancel(self, rfq_id: uuid.UUID, payload: RfqCancel) -> Rfq:
        """Nothing came of it, or what it asks for isn't needed any more."""
        rfq = await self.desk.to_change(rfq_id, payload.version)
        rfq.status = RFQ_MACHINE.target("cancel", rfq.status)
        rfq.cancelled_at, rfq.cancel_reason = datetime.now(UTC), payload.reason
        return await self.desk.committed(rfq)

    async def _ask_for(self, rfq: Rfq, line_ids: Sequence[uuid.UUID] | None) -> None:
        lines = await self.desk.requests.lines_of(rfq.purchase_request_id)
        known = {line.id for line in lines}
        if line_ids is not None:
            _check_lines(line_ids, known)
            known = set(line_ids)
        self.session.add_all(
            RfqLine(
                id=uuid.uuid7(),
                organization_id=rfq.organization_id,
                rfq_id=rfq.id,
                purchase_request_line_id=line.id,
            )
            for line in lines
            if line.id in known
        )


def _check_lines(line_ids: Sequence[uuid.UUID], known: Collection[uuid.UUID]) -> None:
    """Each is the purchase request's, and named once."""
    for index, line_id in enumerate(line_ids):
        if line_id not in known:
            raise invalid(f"request_line_ids.{index}")
        if line_id in line_ids[:index]:
            raise invalid(f"request_line_ids.{index}", FieldErrorCode.NOT_UNIQUE)
