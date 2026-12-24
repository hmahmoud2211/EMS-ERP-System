"""What suppliers quote, as whoever buys writes it down (D-168): one quotation for each supplier
that was asked, corrected until one of them is selected."""

import uuid
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.documents.interface import has_documents
from app.modules.procurement.enums import RfqStatus
from app.modules.procurement.exceptions import ProcurementError, procurement_error
from app.modules.procurement.models import (
    SUPPLIER_QUOTATION,
    Rfq,
    RfqSupplier,
    SupplierQuotation,
    SupplierQuotationLine,
)
from app.modules.procurement.repositories.rfqs import quantities_of
from app.modules.procurement.schemas.quotations import (
    SupplierQuotationCreate,
    SupplierQuotationLineWrite,
    SupplierQuotationUpdate,
)
from app.modules.procurement.schemas.requests import MAX_TOTAL
from app.modules.procurement.services.comparison import line_amount
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.rfq_desk import RfqDesk
from app.shared.services.currencies import check_currency
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version


class SupplierQuotations:
    def __init__(self, desk: RfqDesk) -> None:
        self.desk = desk
        self.session = desk.session

    async def create(self, payload: SupplierQuotationCreate) -> SupplierQuotation:
        if await self.desk.rfqs.get(payload.rfq_id) is None:
            raise invalid("rfq_id")
        rfq = await self._open(payload.rfq_id)
        await self.desk.check_still_wanted(rfq)
        asked = await self.desk.asked.one(
            RfqSupplier.rfq_id == rfq.id, RfqSupplier.supplier_id == payload.supplier_id
        )
        if asked is None:
            raise invalid("supplier_id")
        if await self.desk.quotations.any(
            SupplierQuotation.rfq_id == rfq.id, SupplierQuotation.supplier_id == asked.supplier_id
        ):
            raise procurement_error(ProcurementError.QUOTATION_EXISTS)
        await check_currency(self.session, payload.currency_code)
        asked.declined_at = asked.decline_note = None
        quotation = SupplierQuotation(
            id=uuid.uuid7(), organization_id=self.desk.organization_id, lines_total=Decimal(0)
        )
        self._write(quotation, payload.model_dump(exclude={"lines"}))
        await self._write_lines(quotation, payload.lines)
        return await self._committed(rfq, quotation)

    async def update(
        self, quotation_id: uuid.UUID, payload: SupplierQuotationUpdate
    ) -> SupplierQuotation:
        rfq, quotation = await self._to_change(quotation_id)
        ensure_version(quotation.version, payload.version)
        changes = payload.changes()
        changes.pop("lines", None)
        if changes.get("currency_code", quotation.currency_code) != quotation.currency_code:
            await check_currency(self.session, changes["currency_code"])
        self._write(quotation, changes)
        if payload.lines is not None:
            for line in await self.desk.quoted.all(
                SupplierQuotationLine.quotation_id == quotation_id
            ):
                await self.session.delete(line)
            await self.session.flush()
            await self._write_lines(quotation, payload.lines)
            # A price that moves from one line to another leaves the total as it was.
            quotation.updated_at = datetime.now(UTC)
        return await self._committed(rfq, quotation)

    async def delete(self, quotation_id: uuid.UUID) -> None:
        """One written down by mistake, or taken back by the supplier."""
        rfq, quotation = await self._to_change(quotation_id)
        organization_id = self.desk.organization_id
        if await has_documents(self.session, organization_id, SUPPLIER_QUOTATION, quotation_id):
            raise AppError(ErrorCode.RECORD_IN_USE)
        await self.session.delete(quotation)
        rfq.updated_at = datetime.now(UTC)
        await self.session.commit()

    async def _open(self, rfq_id: uuid.UUID) -> Rfq:
        rfq = await self.desk.to_change(rfq_id)
        if rfq.status != RfqStatus.SENT:
            raise procurement_error(ProcurementError.RFQ_LOCKED)
        return rfq

    async def _to_change(self, quotation_id: uuid.UUID) -> tuple[Rfq, SupplierQuotation]:
        quotation = found(await self.desk.quotations.get(quotation_id))
        rfq = await self._open(quotation.rfq_id)
        return rfq, found(await self.desk.quotations.get(quotation_id, lock=True))

    def _write(self, quotation: SupplierQuotation, changes: Mapping[str, Any]) -> None:
        apply(quotation, changes)
        # Today, wherever the caller is.
        if quotation.received_on > (datetime.now(UTC) + timedelta(days=1)).date():
            raise invalid("received_on", FieldErrorCode.OUT_OF_RANGE)
        if quotation.valid_until is not None and quotation.valid_until < quotation.received_on:
            raise invalid("valid_until", FieldErrorCode.OUT_OF_RANGE)
        quotation.total = quotation.lines_total + quotation.delivery_cost

    async def _write_lines(
        self, quotation: SupplierQuotation, lines: Sequence[SupplierQuotationLineWrite]
    ) -> None:
        quantities = await quantities_of(self.session, quotation.organization_id, quotation.rfq_id)
        total, seen = Decimal(0), set[uuid.UUID]()
        for index, line in enumerate(lines):
            field = f"lines.{index}.rfq_line_id"
            if line.rfq_line_id not in quantities:
                raise invalid(field)
            if line.rfq_line_id in seen:
                raise invalid(field, FieldErrorCode.NOT_UNIQUE)
            seen.add(line.rfq_line_id)
            total += line_amount(quantities[line.rfq_line_id], line.unit_price)
        if total > MAX_TOTAL:
            raise invalid("lines", FieldErrorCode.OUT_OF_RANGE)
        quotation.lines_total = total
        quotation.total = total + quotation.delivery_cost
        self.session.add(quotation)
        await self.session.flush()
        self.session.add_all(
            SupplierQuotationLine(
                id=uuid.uuid7(),
                organization_id=quotation.organization_id,
                quotation_id=quotation.id,
                **line.model_dump(),
            )
            for line in lines
        )

    async def _committed(self, rfq: Rfq, quotation: SupplierQuotation) -> SupplierQuotation:
        # A comparison read before this is out of date.
        rfq.updated_at = datetime.now(UTC)
        await self.session.commit()
        return found(await self.desk.quotations.get(quotation.id))
