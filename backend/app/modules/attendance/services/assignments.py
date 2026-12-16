"""What employees are given to work (D-103): the rules that a schedule and a shift share.

Whatever is given for some days takes the place of what there was on them. One that began before
ends the day before, one that was to last longer goes on afterwards, and the rest of it is as it
was. Nothing else of the employee changes.
"""

import uuid
from collections.abc import Collection, Mapping, Sequence
from datetime import date, timedelta
from typing import Any, ClassVar, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import AssignedDays
from app.modules.attendance.repositories.schedules import ScheduleRepository
from app.modules.attendance.services.setup import lock_setup
from app.modules.employees.interface import employees_in, of_employees_in
from app.modules.organizations.interface import BusinessLocation, find_all
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.records import ReferenceCheck, found, record_scope
from app.shared.services.usage import lock_usage

_DAY: Final = timedelta(days=1)


class AssignmentService[ModelT: AssignedDays]:
    model: ClassVar[type[Any]]
    # What is given, besides the days: what goes on afterwards has the same.
    terms: ClassVar[tuple[str, ...]]

    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.scope = record_scope(access)
        self.organization_id = access.organization_id
        self.records: RecordRepository[ModelT] = RecordRepository(
            session, self.model, access.organization_id
        )
        self.schedules = ScheduleRepository(session, access.organization_id)

    async def page(self, query: ListQuery) -> Page[ModelT]:
        """Of the employees the caller reaches."""
        reached = of_employees_in(self.scope, self.model.employee_id)
        return await paginate(self.session, self.records.scoped(reached), query)

    async def delete(self, assignment_id: uuid.UUID) -> None:
        await lock_setup(self.session, self.organization_id)
        await self.session.delete(found(await self.records.get(assignment_id)))
        await self.session.commit()

    async def _start(self, location_id: uuid.UUID | None) -> None:
        """Before any change. The location stays active until it is committed (`usage`)."""
        if location_id is not None:
            await lock_usage(self.session, self.organization_id)
        await lock_setup(self.session, self.organization_id)

    async def _check_location(self, checks: ReferenceCheck, location_id: uuid.UUID | None) -> None:
        if location_id is None:
            return
        locations = await find_all(
            self.session, self.organization_id, BusinessLocation, [location_id]
        )
        checks.check("business_location_id", locations.get(location_id))

    async def _check_employees(
        self, checks: ReferenceCheck, employee_ids: Sequence[uuid.UUID]
    ) -> None:
        """They are still employed: active or suspended."""
        employed = await employees_in(self.session, self.scope, employee_ids)
        for index, employee_id in enumerate(employee_ids):
            employment = employed.get(employee_id)
            if employment is not None and employment.left_on is None:
                continue
            unknown = employment is None
            code = (
                FieldErrorCode.INVALID_REFERENCE if unknown else FieldErrorCode.INACTIVE_REFERENCE
            )
            checks.details.append(field_detail(f"employee_ids.{index}", code))

    async def _give(
        self,
        employee_ids: Sequence[uuid.UUID],
        first: date,
        last: date | None,
        terms: Mapping[str, Any],
    ) -> list[ModelT]:
        await self._make_room(employee_ids, first, last)
        given = [self._new(each, first, last, terms) for each in dict.fromkeys(employee_ids)]
        ids = [each.id for each in given]
        self.session.add_all(given)
        await self.session.commit()
        saved = await self.records.among(ids)
        return [saved[each] for each in ids]

    async def _make_room(
        self, employee_ids: Sequence[uuid.UUID], first: date, last: date | None
    ) -> None:
        current = await self.schedules.given(self.model, employee_ids, first, last)
        if last is None:
            _refuse_later(employee_ids, {e.employee_id for e in current if e.starts_on > first})
        rest: list[ModelT] = []
        for each in current:
            goes_on = last is not None and (each.ends_on is None or each.ends_on > last)
            if each.starts_on >= first and not goes_on:
                await self.session.delete(each)
            elif each.starts_on >= first and last is not None:
                each.starts_on = last + _DAY
            else:
                if goes_on and last is not None:
                    terms = {name: getattr(each, name) for name in self.terms}
                    rest.append(self._new(each.employee_id, last + _DAY, each.ends_on, terms))
                each.ends_on = first - _DAY
        # Before what takes their place: two never share a day, also between two statements.
        await self.session.flush()
        self.session.add_all(rest)

    def _new(
        self, employee_id: uuid.UUID, first: date, last: date | None, terms: Mapping[str, Any]
    ) -> ModelT:
        record: ModelT = self.model(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            employee_id=employee_id,
            starts_on=first,
            ends_on=last,
            **terms,
        )
        return record


def check_days(first: date, last: date | None, max_days: int | None = None) -> None:
    latest = first + timedelta(days=max_days - 1) if max_days is not None else None
    if last is None or (first <= last and (latest is None or last <= latest)):
        return
    bounds = {"min": first.isoformat()} | ({"max": latest.isoformat()} if latest else {})
    detail = field_detail("ends_on", FieldErrorCode.OUT_OF_RANGE, bounds)
    raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


def _refuse_later(employee_ids: Sequence[uuid.UUID], planned: Collection[uuid.UUID]) -> None:
    """Given for good, it would end what is planned for later without anybody asking."""
    details: list[ErrorDetail] = [
        field_detail(f"employee_ids.{index}", FieldErrorCode.NOT_UNIQUE)
        for index, employee_id in enumerate(employee_ids)
        if employee_id in planned
    ]
    if details:
        raise attendance_error(AttendanceError.LATER_ASSIGNMENT, details)
