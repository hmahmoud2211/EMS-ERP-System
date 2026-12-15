"""Queries for work calendars, their week, branches, and holidays (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection
from datetime import date

from sqlalchemy import Select, exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendar.models import (
    PublicHoliday,
    WorkCalendar,
    WorkCalendarBranch,
    WorkCalendarDay,
)
from app.modules.calendar.working_time import Holiday, Hours, WorkSchedule
from app.modules.organizations.interface import Organization
from app.shared.services.query import ListQuery, Page, paginate

type CalendarPart = WorkCalendar | WorkCalendarDay | WorkCalendarBranch | PublicHoliday


class WorkCalendarRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    def _calendars(self) -> Select[WorkCalendar]:
        return select(WorkCalendar).where(WorkCalendar.organization_id == self.organization_id)

    async def page(self, query: ListQuery) -> Page[WorkCalendar]:
        return await paginate(self.session, self._calendars(), query)

    async def get(self, calendar_id: uuid.UUID) -> WorkCalendar | None:
        statement = self._calendars().where(WorkCalendar.id == calendar_id)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def default(self) -> WorkCalendar | None:
        statement = self._calendars().where(WorkCalendar.is_default)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def in_use(self, branch_id: uuid.UUID | None) -> WorkCalendar | None:
        """The calendar the branch uses, else the organization's default, if there is one."""
        used = exists().where(
            WorkCalendarBranch.work_calendar_id == WorkCalendar.id,
            WorkCalendarBranch.branch_id == branch_id,
        )
        statement = (
            self._calendars().where(used | WorkCalendar.is_default).order_by(used.desc()).limit(1)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def days(
        self, calendar_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, list[WorkCalendarDay]]:
        """Each calendar's working days, Monday first."""
        statement = (
            select(WorkCalendarDay)
            .where(
                WorkCalendarDay.organization_id == self.organization_id,
                WorkCalendarDay.work_calendar_id.in_(calendar_ids),
            )
            .order_by(WorkCalendarDay.weekday)
        )
        by_calendar = defaultdict(list)
        for day in (await self.session.execute(statement)).scalars():
            by_calendar[day.work_calendar_id].append(day)
        return by_calendar

    async def branches(
        self, calendar_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, list[WorkCalendarBranch]]:
        statement = (
            select(WorkCalendarBranch)
            .where(
                WorkCalendarBranch.organization_id == self.organization_id,
                WorkCalendarBranch.work_calendar_id.in_(calendar_ids),
            )
            .order_by(WorkCalendarBranch.branch_id)
        )
        by_calendar = defaultdict(list)
        for link in (await self.session.execute(statement)).scalars():
            by_calendar[link.work_calendar_id].append(link)
        return by_calendar

    async def branches_taken(self, branch_ids: Collection[uuid.UUID]) -> set[uuid.UUID]:
        """The branches among `branch_ids` that already use a calendar of their own."""
        statement = select(WorkCalendarBranch.branch_id).where(
            WorkCalendarBranch.organization_id == self.organization_id,
            WorkCalendarBranch.branch_id.in_(branch_ids),
        )
        return set((await self.session.execute(statement)).scalars())

    def _holidays(self, calendar_id: uuid.UUID) -> Select[PublicHoliday]:
        return select(PublicHoliday).where(
            PublicHoliday.organization_id == self.organization_id,
            PublicHoliday.work_calendar_id == calendar_id,
        )

    async def holidays(self, calendar_id: uuid.UUID, query: ListQuery) -> Page[PublicHoliday]:
        return await paginate(self.session, self._holidays(calendar_id), query)

    async def holiday(self, calendar_id: uuid.UUID, holiday_id: uuid.UUID) -> PublicHoliday | None:
        statement = self._holidays(calendar_id).where(PublicHoliday.id == holiday_id)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def schedule(self, calendar: WorkCalendar, start: date, end: date) -> WorkSchedule:
        """The calendar's days from `start` to `end`, both included."""
        holidays = self._holidays(calendar.id).where(
            PublicHoliday.starts_on <= end, PublicHoliday.ends_on >= start
        )
        days = (await self.days([calendar.id])).get(calendar.id, [])
        return WorkSchedule(
            work_calendar_id=calendar.id,
            timezone=calendar.timezone or await self.organization_timezone(),
            start=start,
            end=end,
            week={day.weekday: Hours(day.start_time, day.end_time) for day in days},
            holidays=tuple(
                Holiday(each.starts_on, each.ends_on, each.is_half_day, each.name_en, each.name_ar)
                for each in (await self.session.execute(holidays)).scalars()
            ),
        )

    async def organization_timezone(self) -> str:
        statement = select(Organization.timezone).where(Organization.id == self.organization_id)
        return (await self.session.execute(statement)).scalar_one()

    def add(self, *records: CalendarPart) -> None:
        self.session.add_all(records)
