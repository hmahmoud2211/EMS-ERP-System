"""The organization's number formats and counters: `/document-sequences` (D-088).

Every type a module declares is listed, with the organization's own format or the type's default.
The reset policy is fixed once a number has been issued: a new period scheme could repeat numbers.
"""

import uuid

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
)
from app.modules.settings.services.numbering import effective_format, today_in
from app.shared.registries import ModuleRegistry
from app.shared.services.numbering import (
    PERIOD_TOKENS,
    DocumentType,
    NumberFormat,
    period_of,
    render,
)
from app.shared.services.records import organization_wide_scope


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
        if not new.names_its_period():
            tokens = ", ".join(PERIOD_TOKENS[new.reset])
            detail = field_detail(
                "prefix",
                FieldErrorCode.INVALID_FORMAT,
                {"tokens": tokens},
                message_key="errors.settings.sequence_prefix_needs_period",
            )
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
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

    async def set_next_number(self, code: str, next_number: int) -> DocumentSequenceRead:
        """Sets the counter of today's period. Never back to a number already issued; a gapless
        sequence only before its first number of the period."""
        document_type = self._type(code)
        stored = await self.repository.format(self.organization_id, code)
        fiscal_month, zone = await self.repository.calendar(self.organization_id)
        reset = effective_format(document_type, stored).reset
        period = period_of(reset, today_in(zone), fiscal_month)
        counter = await self.repository.locked_counter(self.organization_id, code, period)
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
        last_values: dict[tuple[str, str], int],
        fiscal_month: int,
        zone: str,
    ) -> DocumentSequenceRead:
        number_format = effective_format(document_type, stored)
        today = today_in(zone)
        period = period_of(number_format.reset, today, fiscal_month)
        next_number = last_values.get((document_type.code, period), 0) + 1
        return DocumentSequenceRead(
            document_type=document_type.code,
            module_id=document_type.module_id,
            gapless=document_type.gapless,
            customized=stored is not None,
            prefix=number_format.prefix,
            padding=number_format.padding,
            reset_policy=number_format.reset,
            period=period,
            next_number=next_number,
            preview=render(number_format, next_number, today, fiscal_month),
        )
