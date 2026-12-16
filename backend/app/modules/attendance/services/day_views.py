"""Read models of employees' days (D-103, D-104), with a fixed number of queries however many
there are."""

import uuid
from collections.abc import Collection, Iterable, Mapping, Sequence
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import AttendanceRecord, Shift, Stay
from app.modules.attendance.plan import PlannedDay
from app.modules.attendance.repositories.records import AttendanceRepository
from app.modules.attendance.schemas.days import AttendanceDay, StayRead
from app.modules.attendance.schemas.work_days import WorkDay
from app.modules.attendance.services.assignment_views import locations_of
from app.modules.attendance.services.day_parts import (
    Locations,
    attendance,
    kept_plan,
    stay_read,
    work_day,
)
from app.shared.repositories.records import RecordRepository

type Planned = Mapping[uuid.UUID, Sequence[PlannedDay]]
type Records = Mapping[tuple[uuid.UUID, date], AttendanceRecord]


class DayViews:
    """Of employees the caller may already see."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.repository = AttendanceRepository(session, organization_id)

    async def planned(self, days: Sequence[PlannedDay]) -> list[WorkDay]:
        locations = await self._locations(days)
        return [WorkDay.model_validate(work_day(day, locations)) for day in days]

    async def recorded(self, planned: Planned) -> dict[uuid.UUID, list[AttendanceDay]]:
        """Each one's planned days, with what was recorded of them."""
        records = await self.records(planned)
        stays = await self.repository.stays([record.id for record in records.values()])
        overtime = await self.repository.overtime(records.keys())
        kept = await self.kept(planned, records)
        places = {stay.business_location_id for each in stays.values() for stay in each}
        locations = await self._locations([day for days in kept.values() for day in days], places)

        def view(employee_id: uuid.UUID, day: PlannedDay) -> AttendanceDay:
            key = (employee_id, day.date)
            record = records.get(key)
            worked = None
            if record is not None:
                of_day = stays.get(record.id, [])
                worked = attendance(record, of_day, overtime.get(key, 0), locations)
            return AttendanceDay.model_validate(work_day(day, locations) | {"attendance": worked})

        return {
            employee_id: [view(employee_id, day) for day in days]
            for employee_id, days in kept.items()
        }

    async def records(self, planned: Planned) -> Records:
        """Those of the planned days, by employee and day."""
        dates = [day.date for days in planned.values() for day in days]
        if not dates:
            return {}
        records = await self.repository.records(planned.keys(), min(dates), max(dates))
        return {(record.employee_id, record.work_date): record for record in records}

    async def kept(self, planned: Planned, records: Records) -> dict[uuid.UUID, list[PlannedDay]]:
        """A recorded day has the plan its record keeps, and any other the plan as it is now."""
        ids = {record.shift_id for record in records.values() if record.shift_id is not None}
        shifts = await RecordRepository(self.session, Shift, self.organization_id).among(ids)

        def plan(employee_id: uuid.UUID, day: PlannedDay) -> PlannedDay:
            record = records.get((employee_id, day.date))
            return day if record is None else kept_plan(record, shifts, day)

        return {
            employee_id: [plan(employee_id, day) for day in days]
            for employee_id, days in planned.items()
        }

    async def stays(self, stays: Sequence[Stay]) -> list[StayRead]:
        locations = await self._locations((), {stay.business_location_id for stay in stays})
        return [stay_read(stay, locations) for stay in stays]

    async def _locations(
        self, days: Iterable[PlannedDay], others: Collection[uuid.UUID | None] = ()
    ) -> Locations:
        places = {day.work.business_location_id for day in days if day.work is not None}
        return await locations_of(self.session, self.organization_id, places.union(others))
