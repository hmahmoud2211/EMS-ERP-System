"""Allocating document numbers (D-029, D-088).

A number is taken in the transaction that creates or posts the document. Its period's counter row
stays locked until that transaction ends, so concurrent documents of the same type wait for each
other, and a rollback returns the number: no number is skipped. Take the number as late as the
transaction allows, just before the document is written, to keep that wait short.
"""

import uuid
from datetime import date, datetime
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.settings.models import DocumentSequence
from app.modules.settings.repositories.sequences import SequenceRepository
from app.shared.services.numbering import (
    NO_SERIES,
    DocumentType,
    NumberFormat,
    ResetPolicy,
    period_of,
    render,
)


def effective_format(document_type: DocumentType, stored: DocumentSequence | None) -> NumberFormat:
    """The organization's own format, or the type's default."""
    if stored is None:
        return document_type.default
    return NumberFormat(stored.prefix, stored.padding, ResetPolicy(stored.reset_policy))


def today_in(zone: str) -> date:
    return datetime.now(ZoneInfo(zone)).date()


async def allocate_number(
    session: AsyncSession,
    document_type: DocumentType,
    organization_id: uuid.UUID,
    on: date,
    series: str = NO_SERIES,
) -> str:
    """The next number of a document of `document_type` dated `on`, such as `REQ-2026-00042`.

    It belongs to the caller's transaction: commit the document with it. `series` names the counter
    of a type numbered by series, such as the journal's code.
    """
    if document_type.by_series != bool(series):
        msg = f"{document_type.code} needs a series exactly when it is numbered by series"
        raise ValueError(msg)
    repository = SequenceRepository(session)
    fiscal_month, _ = await repository.calendar(organization_id)
    stored = await repository.format(organization_id, document_type.code)
    number_format = effective_format(document_type, stored)
    period = period_of(number_format.reset, on, fiscal_month)
    value = await repository.take_next(organization_id, document_type.code, series, period)
    return render(number_format, value, on, fiscal_month, series)
