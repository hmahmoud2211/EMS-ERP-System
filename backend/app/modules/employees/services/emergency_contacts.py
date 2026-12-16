"""Whom to call if something happens to an employee (D-100)."""

import uuid
from collections.abc import Iterable

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.models import EmergencyContact
from app.modules.employees.schemas.personal import (
    MAX_EMERGENCY_CONTACTS,
    EmergencyContactCreate,
    EmergencyContactUpdate,
)
from app.modules.employees.services.base import EmployeeServiceBase
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import apply, found
from app.shared.services.versioning import ensure_version


class EmergencyContactService(EmployeeServiceBase):
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        super().__init__(session, access)
        self.contacts = RecordRepository(session, EmergencyContact, self.scope.organization_id)

    async def of(self, employee_id: uuid.UUID) -> list[EmergencyContact]:
        await self.get(employee_id)
        return await self._of(employee_id)

    async def create(
        self, employee_id: uuid.UUID, payload: EmergencyContactCreate
    ) -> EmergencyContact:
        found(await self.repository.lock(employee_id))  # One at a time, so the limit holds.
        if len(await self._of(employee_id)) >= MAX_EMERGENCY_CONTACTS:
            raise employees_error(EmployeesError.TOO_MANY_EMERGENCY_CONTACTS)
        (contact,) = self.add(employee_id, [payload])
        return await self._saved(contact)

    def add(
        self, employee_id: uuid.UUID, payloads: Iterable[EmergencyContactCreate]
    ) -> list[EmergencyContact]:
        """In the caller's transaction."""
        contacts = [
            EmergencyContact(
                id=uuid.uuid7(),
                organization_id=self.scope.organization_id,
                employee_id=employee_id,
                **payload.model_dump(),
            )
            for payload in payloads
        ]
        self.session.add_all(contacts)
        return contacts

    async def update(
        self, employee_id: uuid.UUID, contact_id: uuid.UUID, payload: EmergencyContactUpdate
    ) -> EmergencyContact:
        contact = await self._contact(employee_id, contact_id)
        ensure_version(contact.version, payload.version)
        apply(contact, payload.changes())
        return await self._saved(contact)

    async def delete(self, employee_id: uuid.UUID, contact_id: uuid.UUID) -> None:
        await self.session.delete(await self._contact(employee_id, contact_id))
        await self.session.commit()

    async def _of(self, employee_id: uuid.UUID) -> list[EmergencyContact]:
        contacts = await self.contacts.all(
            EmergencyContact.employee_id == employee_id, order_by=(EmergencyContact.id,)
        )
        return list(contacts)

    async def _contact(self, employee_id: uuid.UUID, contact_id: uuid.UUID) -> EmergencyContact:
        of_employee = EmergencyContact.employee_id == employee_id
        return found(await self.contacts.one(EmergencyContact.id == contact_id, of_employee))

    async def _saved(self, contact: EmergencyContact) -> EmergencyContact:
        await self.session.commit()
        await self.session.refresh(contact)  # Its times are set by the database.
        return contact
