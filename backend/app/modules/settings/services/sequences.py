"""The organization's number formats and counters: `/document-sequences` (D-088).

Every type a module declares is listed, with the organization's own format or the type's default.
The reset policy is fixed once a number has been issued: a new period scheme could repeat numbers.
"""

import uuid
from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.settings.exceptions import SettingsError, settings_error
from app.modules.settings.models import DocumentSequence
from app.modules.settings.repositories.sequences import SequenceRepository
from app.modules.settings.schemas.sequences import (
    DocumentSequenceRead,
    DocumentSequenceUpdate,
    NextNumber,
    SeriesNumber,
)
from app.modules.settings.services.numbering import effective_format, today_in
from app.shared.registries import ModuleRegistry
from app.shared.services.numbering import (
    NO_SERIES,
    SERIES_PLACEHOLDER,
    DocumentType,
    NumberFormat,
    period_of,
    render,
)
from app.shared.services.records import organization_wide_scope

# The last number issued in each series, by document type and period.
type LastValues = Mapping[tuple[str, str], Mapping[str, int]]


def _ensure_unique_numbers(number_format: NumberFormat, document_type: DocumentType) -> None:
    """The prefix names what its counter restarts by, and a series only where there are some."""
    by_series = document_type.by_series
    params = {}
    if missing := number_format.missing_tokens(by_series=by_series):
        params = {"tokens": ", ".join(missing)}
    elif by_series or SERIES_PLACEHOLDER not in number_format.prefix:
        return
    key = "errors.settings.sequence_prefix_needs_period" if params else None
    detail = field_detail("prefix", FieldErrorCode.INVALID_FORMAT, params, message_key=key)
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


def _ensure_series(document_type: DocumentType, series: str | None) -> None:
    if document_type.by_series == (series is not None):
        return
    missing = document_type.by_series
    code = FieldErrorCode.REQUIRED if missing else FieldErrorCode.UNKNOWN_FIELD
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail("series", code)])


class SequenceService:
    def __init__(
        self, session: AsyncSession, access: AccessContext, registry: ModuleRegistry
    ) -> None:
        self.session = session
        self.organization_id: uuid.UUID = organization_wide_scope(access).organization_id
        self.types = registry.numbering.types
        self.repository = SequenceRepository(session)

    async def list(self) -> list[DocumentSequenceRead]:
        formats = await self.repository.formats(self.organization_id)
        last_values = await self.repository.last_values(self.organization_id)
        fiscal_month, zone = await self.repository.calendar(self.organization_id)
        return [
            self._read(self.types[code], formats.get(code), last_values, fiscal_month, zone)
            for code in sorted(self.types)
        ]

    async def get(self, code: str) -> DocumentSequenceRead:
        document_type = self._type(code)
        stored = await self.repository.format(self.organization_id, code)
        last_values = await self.repository.last_values(self.organization_id)
        fiscal_month, zone = await self.repository.calendar(self.organization_id)
        return self._read(document_type, stored, last_values, fiscal_month, zone)

    async def replace(self, code: str, payload: DocumentSequenceUpdate) -> DocumentSequenceRead:
        document_type = self._type(code)
        new = NumberFormat(payload.prefix, payload.padding, payload.reset_policy)
        _ensure_unique_numbers(new, document_type)
        stored = await self.repository.format(self.organization_id, code, lock=True)
        current = effective_format(document_type, stored)
        if new.reset != current.reset and await self.repository.any_issued(
            self.organization_id, code
        ):
            raise settings_error(SettingsError.SEQUENCE_RESET_LOCKED)
        if stored is None:
            stored = DocumentSequence(organization_id=self.organization_id, document_type=code)
            self.session.add(stored)
        stored.prefix, stored.padding, stored.reset_policy = new.prefix, new.padding, new.reset
        await self.session.commit()
        return await self.get(code)

    async def set_next_number(self, code: str, payload: NextNumber) -> DocumentSequenceRead:
        """Sets the counter of today's period. Never back to a number already issued; a gapless
        sequence only before its first number of the period."""
        document_type, next_number = self._type(code), payload.next_number
        _ensure_series(document_type, payload.series)
        stored = await self.repository.format(self.organization_id, code)
        fiscal_month, zone = await self.repository.calendar(self.organization_id)
        reset = effective_format(document_type, stored).reset
        period = period_of(reset, today_in(zone), fiscal_month)
        counter = await self.repository.locked_counter(
            self.organization_id, code, payload.series or NO_SERIES, period
        )
        last = counter.last_value
        if next_number <= last:
            detail = field_detail("next_number", FieldErrorCode.OUT_OF_RANGE, {"min": last + 1})
            raise settings_error(SettingsError.SEQUENCE_NUMBER_ISSUED, [detail])
        if document_type.gapless and last > 0 and next_number != last + 1:
            raise settings_error(SettingsError.SEQUENCE_GAPLESS)
        counter.last_value = next_number - 1
        await self.session.commit()
        return await self.get(code)

    def _type(self, code: str) -> DocumentType:
        document_type = self.types.get(code)
        if document_type is None:
            raise AppError(ErrorCode.NOT_FOUND)
        return document_type

    @staticmethod
    def _read(
        document_type: DocumentType,
        stored: DocumentSequence | None,
        last_values: LastValues,
        fiscal_month: int,
        zone: str,
    ) -> DocumentSequenceRead:
        number_format = effective_format(document_type, stored)
        today = today_in(zone)
        period = period_of(number_format.reset, today, fiscal_month)
        issued = last_values.get((document_type.code, period), {})

        def preview(next_number: int, series: str) -> str:
            return render(number_format, next_number, today, fiscal_month, series)

        by_series = document_type.by_series
        next_number = issued.get(NO_SERIES, 0) + 1
        return DocumentSequenceRead(
            document_type=document_type.code,
            module_id=document_type.module_id,
            gapless=document_type.gapless,
            customized=stored is not None,
            prefix=number_format.prefix,
            padding=number_format.padding,
            reset_policy=number_format.reset,
            period=period,
            by_series=by_series,
            next_number=None if by_series else next_number,
            preview=preview(1, SERIES_PLACEHOLDER)
            if by_series
            else preview(next_number, NO_SERIES),
            series=[
                SeriesNumber(series=name, next_number=last + 1, preview=preview(last + 1, name))
                for name, last in issued.items()
                if name != NO_SERIES
            ],
        )
