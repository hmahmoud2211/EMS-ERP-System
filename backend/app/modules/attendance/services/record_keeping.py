"""Keeping an employee's recorded days (D-104).

Everything that changes one takes the employee's lock first, so a check-in, a correction, and the
closing of the day run one after the other, and each sees what the others left.
"""

import uuid
from collections.abc import Iterable, Sequence
from datetime import date, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.assessment import Span, assess, expect
from app.modules.attendance.enums import AttendanceStatus
from app.modules.attendance.events import DAY_LEFT_OPEN, DayLeftOpen
from app.modules.attendance.models import AttendanceRecord, Stay
from app.modules.attendance.moments import closes_at
from app.modules.attendance.plan import PlannedDay
from app.modules.attendance.repositories.records import AttendanceRepository
from app.modules.attendance.schemas.settings import AttendanceSettingsRead
from app.modules.attendance.services.attendance_settings import grace_of
from app.shared.services.locks import lock_for_transaction
from app.shared.services.outbox import emit

EMPLOYEE_LOCK: Final = "attendance.employee"


async def lock_employee(session: AsyncSession, employee_id: uuid.UUID) -> None:
    """Before any of their records is read, and after the approval of a request, which an
    approver's decision locks first."""
    await lock_for_transaction(session, EMPLOYEE_LOCK, employee_id)


async def lock_employees(session: AsyncSession, employee_ids: Iterable[uuid.UUID]) -> None:
    """In one order, so two that lock several never wait for each other."""
    for employee_id in sorted(employee_ids):
        await lock_employee(session, employee_id)


class RecordKeeper:
    def __init__(
        self,
        session: AsyncSession,
        organization_id: uuid.UUID,
        settings: AttendanceSettingsRead,
        now: datetime,
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.repository = AttendanceRepository(session, organization_id)
        self.grace = grace_of(settings)
        self.now = now

    async def recorded(
        self, employee_id: uuid.UUID, on: date
    ) -> tuple[AttendanceRecord, list[Stay]] | None:
        """The day's record, with the stays that count."""
        record = await self.repository.record(employee_id, on)
        if record is None:
            return None
        return record, (await self.repository.stays([record.id]))[record.id]

    def begin(self, employee_id: uuid.UUID, day: PlannedDay) -> AttendanceRecord:
        """A day nothing was recorded of yet, with its plan as it is now. `keep` adds it."""
        record = AttendanceRecord(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            employee_id=employee_id,
            work_date=day.date,
        )
        expect(record, day)
        return record

    async def of_stay(self, stay: Stay) -> tuple[AttendanceRecord, list[Stay]]:
        """The record the stay belongs to, with all that count."""
        record = await self.session.get_one(
            AttendanceRecord, stay.attendance_record_id, populate_existing=True
        )
        return record, (await self.repository.stays([record.id]))[record.id]

    def settle(
        self, record: AttendanceRecord, stays: Sequence[Stay], *, reopen: bool = False
    ) -> None:
        """What the day comes to with these stays, in order of time. `reopen`: a closed day is open
        again while its last check-in still leaves time to check out."""
        last = stays[-1].check_in_at if stays else None
        record.closes_at = closes_at(
            record.work_date, record.timezone, record.planned_ends_at, last
        )
        if reopen and record.closes_at > self.now:
            record.closed_at = None
        spans = [Span(stay.check_in_at, stay.check_out_at) for stay in stays]
        result = assess(record, spans, self.grace, closed=record.closed_at is not None)
        record.status = result.status
        record.worked_minutes = result.worked_minutes
        record.late_minutes = result.late_minutes
        record.early_leave_minutes = result.early_leave_minutes
        record.extra_minutes = result.extra_minutes

    async def close(self, record: AttendanceRecord, stays: Sequence[Stay]) -> None:
        """Nobody checks in or out that day any more. Whoever didn't check out is told."""
        record.closed_at = self.now
        self.settle(record, stays)
        if record.status != AttendanceStatus.INCOMPLETE:
            return
        await emit(
            self.session,
            DAY_LEFT_OPEN,
            DayLeftOpen(employee_id=record.employee_id, work_date=record.work_date),
            aggregate_id=record.id,
            organization_id=self.organization_id,
        )

    async def keep(self, record: AttendanceRecord, *stays: Stay) -> None:
        """Adds the record before its new stays, which name it."""
        self.session.add(record)
        await self.session.flush()
        self.session.add_all(stays)
        await self.session.flush()
