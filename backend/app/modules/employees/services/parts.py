"""The records of one kind that an employee has a few of, such as their certificates (D-101).

They are read and changed only through their employee, so whoever can't reach the employee finds
none. Changes to what belongs to one employee wait for each other on the employee's row, so a
limit or a rule across them holds. A kind declares itself:

    class ExperienceService(PartService[Experience]):
        model = Experience
        limit = 30
        days = ("starts_on", "ends_on")
"""

import uuid
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.employees.exceptions import EmployeesError, employees_error
from app.modules.employees.services.base import EmployeeServiceBase
from app.modules.employees.services.files import PAPER
from app.modules.employees.services.own import OwnRecord
from app.shared.models.papers import PapersMixin
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.base import RequestSchema, UpdateSchema
from app.shared.services.files.papers import delete_with_papers, take_files
from app.shared.services.integrity import guarded_write
from app.shared.services.records import apply, found, merged
from app.shared.services.versioning import ensure_version


class PartService[ModelT](EmployeeServiceBase):
    model: ClassVar[type[Any]]
    # Far more than anybody has: one response carries them all.
    limit: ClassVar[int]
    order_by: ClassVar[Sequence[Any]] = ()
    # What to load with each, besides its files.
    options: ClassVar[Sequence[Any]] = ()
    # A first and a last day, in that order.
    days: ClassVar[tuple[str, str] | None] = None
    # Constraint name -> request field, for violations reported by the database.
    constraints: ClassVar[Mapping[str, str]] = {}

    def __init__(self, session: AsyncSession, access: AccessContext | OwnRecord) -> None:
        super().__init__(session, access)
        self.has_papers = issubclass(self.model, PapersMixin)
        papers = (selectinload(self.model.files),) if self.has_papers else ()
        self.parts: RecordRepository[ModelT] = RecordRepository(
            session, self.model, self.scope.organization_id, *self.options, *papers
        )

    async def of(self, employee_id: uuid.UUID) -> list[ModelT]:
        await self.ensure_reached(employee_id)
        return await self._of(employee_id)

    async def create(self, employee_id: uuid.UUID, payload: RequestSchema) -> ModelT:
        await self.lock(employee_id)
        if len(await self._of(employee_id)) >= self.limit:
            raise employees_error(EmployeesError.LIST_FULL)
        return await self._saved(await self.add(employee_id, payload))

    async def add(self, employee_id: uuid.UUID, payload: RequestSchema) -> ModelT:
        """In the caller's transaction."""
        part: ModelT = self.model(
            id=uuid.uuid7(),
            organization_id=self.scope.organization_id,
            employee_id=employee_id,
        )
        await self._write(part, payload.model_dump())
        return part

    async def update(
        self, employee_id: uuid.UUID, part_id: uuid.UUID, payload: UpdateSchema
    ) -> ModelT:
        await self.lock(employee_id)
        part: Any = await self._part(employee_id, part_id)
        ensure_version(part.version, payload.version)
        await self._write(part, payload.changes())
        return await self._saved(part)

    async def delete(self, employee_id: uuid.UUID, part_id: uuid.UUID) -> None:
        await self.lock(employee_id)
        await delete_with_papers(self.session, await self._part(employee_id, part_id))
        await self.session.commit()

    async def _write(self, part: Any, changes: dict[str, Any]) -> None:
        if self.days is not None:
            _check_order(*self.days, merged(part, changes, *self.days))
        if "file_ids" in changes:
            await take_files(
                self.session,
                part,
                "file_ids",
                changes["file_ids"],
                purpose=PAPER,
                uploaded_by=self.user_id,
            )
        async with guarded_write(self.session, self.constraints):
            apply(part, changes)
            self.session.add(part)

    async def _of(self, employee_id: uuid.UUID) -> list[ModelT]:
        of_employee = self.model.employee_id == employee_id
        order_by = (*self.order_by, self.model.id)
        return list(await self.parts.all(of_employee, order_by=order_by))

    async def _part(self, employee_id: uuid.UUID, part_id: uuid.UUID) -> ModelT:
        of_employee = self.model.employee_id == employee_id
        return found(await self.parts.one(self.model.id == part_id, of_employee))

    async def _saved(self, part: Any) -> ModelT:
        part_id = part.id
        await self.session.commit()
        return found(await self.parts.get(part_id))


def _check_order(first: str, last: str, values: Mapping[str, Any]) -> None:
    starts, ends = values[first], values[last]
    if starts is not None and ends is not None and ends < starts:
        detail = field_detail(last, FieldErrorCode.OUT_OF_RANGE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
