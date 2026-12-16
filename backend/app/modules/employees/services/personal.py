"""An employee's personal details (D-100). Reading the national ID itself is a request of its own,
with its own permission, and each one is recorded."""

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.employees.models import PersonalDetails
from app.modules.employees.schemas.personal import ContactDetailsUpdate, PersonalDetailsInput
from app.modules.employees.services.base import CONSTRAINTS, EmployeeServiceBase
from app.modules.employees.services.own import OwnRecord
from app.modules.employees.services.sealed import NATIONAL_ID
from app.shared.repositories.records import RecordRepository
from app.shared.services.audit import record_event
from app.shared.services.encryption import SecretBox
from app.shared.services.integrity import guarded_write
from app.shared.services.records import apply
from app.shared.services.versioning import ensure_version

# Anything earlier is a typing mistake.
EARLIEST_BIRTH = date(1900, 1, 1)


def _check_birth(day: date | None) -> None:
    if day is not None and not EARLIEST_BIRTH <= day < datetime.now(UTC).date():
        detail = field_detail("date_of_birth", FieldErrorCode.OUT_OF_RANGE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


class PersonalDetailsService(EmployeeServiceBase):
    def __init__(
        self, session: AsyncSession, access: AccessContext | OwnRecord, box: SecretBox
    ) -> None:
        super().__init__(session, access)
        self.box = box
        self.records = RecordRepository(session, PersonalDetails, self.scope.organization_id)

    async def details(self, employee_id: uuid.UUID) -> PersonalDetails:
        """An empty record, not saved, for an employee with none."""
        await self.ensure_reached(employee_id)
        return await self._recorded(employee_id) or PersonalDetails(version=0)

    async def national_id(self, employee_id: uuid.UUID) -> str | None:
        await self.ensure_reached(employee_id)
        details = await self._recorded(employee_id)
        if details is None or details.national_id_sealed is None:
            return None
        number = NATIONAL_ID.open(self.box, employee_id, details.national_id_sealed)
        record_event(
            self.session,
            "employees.personal_details.national_id_viewed",
            organization_id=self.scope.organization_id,
            entity_type="employees.personal_details",
            entity_id=employee_id,
        )
        await self.session.commit()
        return number

    async def update(
        self, employee_id: uuid.UUID, payload: ContactDetailsUpdate
    ) -> PersonalDetails:
        """Any field, or only the contact details, which everyone may change of their own."""
        await self.lock(employee_id)
        details = await self._recorded(employee_id)
        ensure_version(details.version if details is not None else 0, payload.version)
        details = await self._write(employee_id, details, payload.changes())
        await self.session.commit()
        await self.session.refresh(details)  # `updated_at` is set by the database.
        return details

    async def add(self, employee_id: uuid.UUID, payload: PersonalDetailsInput) -> None:
        """A new employee's, in the caller's transaction."""
        await self._write(employee_id, None, payload.model_dump(exclude_unset=True))

    async def _recorded(self, employee_id: uuid.UUID) -> PersonalDetails | None:
        return await self.records.one(PersonalDetails.employee_id == employee_id)

    async def _write(
        self, employee_id: uuid.UUID, details: PersonalDetails | None, changes: dict[str, Any]
    ) -> PersonalDetails:
        _check_birth(changes.get("date_of_birth"))
        if "national_id" in changes:
            number = changes.pop("national_id")
            changes["national_id_sealed"] = (
                None if number is None else NATIONAL_ID.seal(self.box, employee_id, number)
            )
        if details is None:
            details = PersonalDetails(
                organization_id=self.scope.organization_id, employee_id=employee_id
            )
        async with guarded_write(self.session, CONSTRAINTS):
            apply(details, changes)
            self.session.add(details)
        return details
