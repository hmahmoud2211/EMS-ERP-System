"""Read models of work calendars and of their days (D-093)."""

import uuid
from collections.abc import Collection
from datetime import time

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.calendar.models import WorkCalendar
from app.modules.calendar.repositories.work_calendars import WorkCalendarRepository
from app.modules.calendar.schemas.days import CalendarDay, CalendarDays, HolidaySummary, Period
from app.modules.calendar.schemas.work_calendars import (
    WorkCalendarRead,
    WorkCalendarSummary,
    WorkingHours,
)
from app.modules.calendar.working_time import WorkDay
from app.modules.organizations.interface import Branch, BranchSummary, find_all
from app.shared.registries import ModuleRegistry
from app.shared.services.records import found


def _clock(value: time) -> str:
    return value.strftime("%H:%M")


class WorkCalendarViews:
    """With a fixed number of queries per page."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.repository = WorkCalendarRepository(session, organization_id)

    async def list_items(self, calendars: Collection[WorkCalendar]) -> list[WorkCalendarRead]:
        ids = [calendar.id for calendar in calendars]
        days, links = await self.repository.days(ids), await self.repository.branches(ids)
        branch_ids = [link.branch_id for each in links.values() for link in each]
        branches = await find_all(self.session, self.organization_id, Branch, branch_ids)
        return [
            WorkCalendarRead(
                **WorkCalendarSummary.model_validate(calendar).model_dump(),
                timezone=calendar.timezone,
                is_default=calendar.is_default,
                days=[
                    WorkingHours(
                        weekday=day.weekday,
                        start_time=_clock(day.start_time),
                        end_time=_clock(day.end_time),
                    )
                    for day in days.get(calendar.id, [])
                ],
                branches=[
                    BranchSummary.model_validate(branches[link.branch_id])
                    for link in links.get(calendar.id, [])
                ],
                version=calendar.version,
                created_at=calendar.created_at,
                updated_at=calendar.updated_at,
            )
            for calendar in calendars
        ]

    async def read(self, calendar: WorkCalendar) -> WorkCalendarRead:
        [read] = await self.list_items([calendar])
        return read


async def days_of(
    session: AsyncSession,
    registry: ModuleRegistry,
    access: AccessContext,
    period: Period,
    calendar_id: uuid.UUID | None,
) -> CalendarDays:
    """The days of the calendar named, else of the one the caller's branch uses."""
    repository = WorkCalendarRepository(session, access.organization_id)
    if calendar_id is not None:
        calendar: WorkCalendar | None = found(await repository.get(calendar_id))
    else:
        placement = None
        if registry.placement_provider is not None:
            placement = await registry.placement_provider.placement(
                session, access.organization_id, access.principal.user_id
            )
        calendar = await repository.in_use(placement.branch_id if placement else None)
    if calendar is None:
        timezone = await repository.organization_timezone()
        return CalendarDays(calendar=None, timezone=timezone, working_days=None, days=[])
    schedule = await repository.schedule(calendar, period.start, period.end)
    return CalendarDays(
        calendar=WorkCalendarSummary.model_validate(calendar),
        timezone=schedule.timezone,
        working_days=schedule.working_days(),
        days=[_day(day) for day in schedule.days()],
    )


def _day(day: WorkDay) -> CalendarDay:
    return CalendarDay(
        date=day.date,
        kind=day.kind,
        start_time=_clock(day.hours.start_time) if day.hours else None,
        end_time=_clock(day.hours.end_time) if day.hours else None,
        holiday=HolidaySummary.model_validate(day.holiday) if day.holiday else None,
    )
