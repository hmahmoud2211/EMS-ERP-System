"""The approved revision goes to the customer, who accepts or declines it (D-126, BUSINESS_WORKFLOWS
A5). The days are the customer's: when it was sent, and when they answered. An answer given within
the validity can be written down after it expired.
"""

import uuid
from datetime import date

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.sales import permissions
from app.modules.sales.enums import REVISION
from app.modules.sales.exceptions import SalesError, sales_error
from app.modules.sales.models import Quotation, QuotationRevision
from app.modules.sales.schemas.quotations import QuotationAnswer, QuotationSend
from app.modules.sales.services.access import SalesDesk
from app.modules.sales.services.approval import today
from app.modules.sales.services.revisions import Revisions, follow


def _out_of_range(field: str) -> AppError:
    detail = field_detail(field, FieldErrorCode.OUT_OF_RANGE)
    return AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


def _check_day(field: str, day: date, earliest: date | None) -> None:
    """Not in the future, and not before what it follows."""
    if day > today() or (earliest is not None and day < earliest):
        raise _out_of_range(field)


class QuotationAnswers:
    def __init__(self, desk: SalesDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.revisions = Revisions(desk.session, desk.organization_id)

    async def send(self, quotation_id: uuid.UUID, payload: QuotationSend) -> Quotation:
        quotation, revision = await self._current(quotation_id, payload.version)
        status = REVISION.target("send", revision.status)
        sent_on = payload.sent_on or today()
        approved_on = revision.approved_at.date() if revision.approved_at else None
        _check_day("sent_on", sent_on, approved_on)
        if revision.valid_until is not None and revision.valid_until < sent_on:
            raise sales_error(SalesError.VALIDITY_PASSED)
        revision.status, revision.sent_on = status, sent_on
        return await self._committed(quotation, revision)

    async def accept(self, quotation_id: uuid.UUID, payload: QuotationAnswer) -> Quotation:
        quotation, revision = await self._current(quotation_id, payload.version)
        status = REVISION.target("accept", revision.status)
        answered_on = self._answered_on(revision, payload)
        if revision.valid_until is not None and revision.valid_until < answered_on:
            raise sales_error(SalesError.VALIDITY_PASSED)
        revision.status, revision.answered_on = status, answered_on
        revision.answer_note = payload.note
        return await self._committed(quotation, revision)

    async def decline(self, quotation_id: uuid.UUID, payload: QuotationAnswer) -> Quotation:
        quotation, revision = await self._current(quotation_id, payload.version)
        status = REVISION.target("decline", revision.status)
        revision.status = status
        revision.answered_on = self._answered_on(revision, payload)
        revision.answer_note = payload.note
        return await self._committed(quotation, revision)

    @staticmethod
    def _answered_on(revision: QuotationRevision, payload: QuotationAnswer) -> date:
        answered_on = payload.answered_on or today()
        _check_day("answered_on", answered_on, revision.sent_on)
        return answered_on

    async def _current(
        self, quotation_id: uuid.UUID, version: int
    ) -> tuple[Quotation, QuotationRevision]:
        quotation = await self.desk.to_change(quotation_id, permissions.UPDATE, version)
        return quotation, await self.revisions.current(quotation)

    async def _committed(self, quotation: Quotation, revision: QuotationRevision) -> Quotation:
        follow(quotation, revision)
        await self.session.commit()
        await self.session.refresh(quotation)
        return quotation
