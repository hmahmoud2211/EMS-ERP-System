"""The signed-in person's own attendance (D-104): where their day stands, and checking in and out.
No permission is needed (PERMISSIONS §6.2)."""

import uuid
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Member
from app.modules.attendance.enums import LocationUse, WorkMode
from app.modules.attendance.models import Stay
from app.modules.attendance.schemas.checks import CheckIn, CheckOut
from app.modules.attendance.schemas.days import AttendanceDay, AttendanceNow
from app.modules.attendance.services.attendance_settings import settings_of
from app.modules.attendance.services.checks import CheckService
from app.modules.attendance.services.day_views import DayViews
from app.modules.attendance.services.days import attendance_days
from app.modules.attendance.services.location_checks import LocationChecks, location_checks
from app.modules.attendance.services.plans import day_at
from app.modules.attendance.services.record_keeping import RecordKeeper
from app.modules.employees.interface import Employment, employees_in, own_employee_id
from app.shared.schemas.period import Period
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.records import found
from app.shared.services.scope import DataScope, OrgScope, Reach


async def own_scope(session: AsyncSession, member: Member) -> tuple[uuid.UUID, OrgScope]:
    """Their employee id, and the scope that reaches only them. `404` for a member of the
    organization who is no employee there."""
    employee_id = found(await own_employee_id(session, member))
    reach = Reach(employee_ids=frozenset({employee_id}))
    return employee_id, OrgScope(member.organization_id, DataScope.OWN, reach)


async def own_checks(
    session: AsyncSession, configuration: ConfigurationSource, member: Member, now: datetime
) -> CheckService:
    employee_id, scope = await own_scope(session, member)
    employment = found((await employees_in(session, scope, [employee_id])).get(employee_id))
    settings = await settings_of(session, member.organization_id)
    keeper = RecordKeeper(session, member.organization_id, settings, now)
    locations = await location_checks(session, member.organization_id, configuration, settings)
    return CheckService(keeper, employment, settings, locations)


class OwnAttendance:
    """Every answer is where the day stands after it."""

    def __init__(
        self,
        session: AsyncSession,
        configuration: ConfigurationSource,
        member: Member,
        now: datetime,
    ) -> None:
        self.session = session
        self.organization_id = member.organization_id
        self.configuration = configuration
        self.member = member
        self.now = now

    async def check_in(self, payload: CheckIn) -> AttendanceNow:
        checks = await own_checks(self.session, self.configuration, self.member, self.now)
        await checks.check_in(payload)
        return await self._state(checks)

    async def check_out(self, payload: CheckOut) -> AttendanceNow:
        checks = await own_checks(self.session, self.configuration, self.member, self.now)
        await checks.check_out(payload)
        return await self._state(checks)

    async def state(self) -> AttendanceNow:
        return await self._state(
            await own_checks(self.session, self.configuration, self.member, self.now)
        )

    async def _state(self, checks: CheckService) -> AttendanceNow:
        open_stay, on = await self._open(checks.keeper, checks.employee_id)
        if on is None:
            day = await day_at(self.session, self.organization_id, checks.employment, self.now)
            on = day.date if day is not None else None
        view = await self._day(checks.employment, on) if on is not None else None
        views = DayViews(self.session, self.organization_id)
        return AttendanceNow(
            day=view,
            open_stay=(await views.stays([open_stay]))[0] if open_stay is not None else None,
            can_check_in=checks.employment.is_active and view is not None and open_stay is None,
            location_check=_asked(checks.locations, view, open_stay),
        )

    async def _open(
        self, keeper: RecordKeeper, employee_id: uuid.UUID
    ) -> tuple[Stay | None, date | None]:
        """The stay they may still check out of, and its day."""
        last = await keeper.repository.last_stay(employee_id)
        if last is None or last.check_out_at is not None:
            return None, None
        record, _ = await keeper.of_stay(last)
        return (last, record.work_date) if self.now <= record.closes_at else (None, None)

    async def _day(self, employment: Employment, on: date) -> AttendanceDay | None:
        scope = OrgScope(self.organization_id, DataScope.ORGANIZATION)
        period = Period(on, on)
        read = await attendance_days(self.session, scope, employment.summary.id, period)
        return read.days[0] if read.days else None


def _asked(locations: LocationChecks, day: AttendanceDay | None, stay: Stay | None) -> LocationUse:
    """Checking out is never refused over a location, and remote work has none."""
    if stay is not None:
        off = locations.use is LocationUse.OFF or stay.work_mode == WorkMode.REMOTE
        return LocationUse.OFF if off else LocationUse.ASKED
    planned = day.work.work_mode if day is not None and day.work is not None else None
    return locations.asked_for(planned)
