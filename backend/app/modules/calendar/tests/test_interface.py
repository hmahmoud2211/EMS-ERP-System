"""What other modules are told about working days (D-093)."""

import uuid
from datetime import date, time
from decimal import Decimal

from app.modules.calendar.interface import DayKind, WorkSchedule, work_schedule
from app.modules.calendar.tests.support import Agenda

# A Sunday to the Saturday after it.
START, END = date(2027, 3, 7), date(2027, 3, 13)


async def scheduled(
    agenda: Agenda, branch_id: uuid.UUID | None, start: date = START, end: date = END
) -> WorkSchedule:
    schedule = await work_schedule(agenda.session, agenda.organization_id, branch_id, start, end)
    assert schedule is not None
    return schedule


async def test_without_a_calendar_there_is_no_answer(agenda: Agenda, elsewhere: Agenda) -> None:
    """Rather than a guess, such as a Monday to Friday week, or another company's calendar."""
    await elsewhere.work_calendar(is_default=True)
    nothing = await work_schedule(
        agenda.session, agenda.organization_id, agenda.records.branch_id, START, END
    )
    assert nothing is None


async def test_a_branch_uses_its_own_calendar_or_the_default(agenda: Agenda) -> None:
    default = await agenda.work_calendar(is_default=True)
    own = await agenda.work_calendar(
        (1, 2, 3, 4, 5, 6),
        branches=[agenda.records.branch_id],
        timezone="Asia/Riyadh",
        start_time=time(8),
        end_time=time(16),
    )
    other_branch = await agenda.branch()
    mine = await scheduled(agenda, agenda.records.branch_id)
    assert (mine.work_calendar_id, mine.timezone) == (own, "Asia/Riyadh")
    assert mine.working_days() == Decimal(6)
    hours = mine.day(START.replace(day=8)).hours
    assert hours is not None
    assert (hours.start_time, hours.end_time) == (time(8), time(16))
    for branch_id in (other_branch, None):
        theirs = await scheduled(agenda, branch_id)
        # The organization's time zone, as the calendar names none.
        assert (theirs.work_calendar_id, theirs.timezone) == (default, "Africa/Cairo")
        assert theirs.working_days() == Decimal(5)


async def test_counts_the_holidays_that_touch_the_period(agenda: Agenda) -> None:
    calendar_id = await agenda.work_calendar(is_default=True)
    other = await agenda.work_calendar()
    # From before it, after it, and two that only meet its edges from outside.
    await agenda.holiday(calendar_id, date(2027, 3, 4), START)
    await agenda.holiday(calendar_id, date(2027, 3, 11), date(2027, 3, 20))
    await agenda.holiday(calendar_id, date(2027, 3, 1), date(2027, 3, 3))
    await agenda.holiday(calendar_id, date(2027, 3, 14))
    await agenda.holiday(calendar_id, date(2027, 3, 9), is_half_day=True)
    await agenda.holiday(other, date(2027, 3, 8))
    schedule = await scheduled(agenda, None)
    assert len(schedule.holidays) == 3
    assert schedule.working_days() == Decimal("2.5")
    assert schedule.day(START).kind is DayKind.HOLIDAY
    # Also one that starts on the last day of the period.
    to_thursday = await scheduled(agenda, None, end=date(2027, 3, 11))
    assert to_thursday.working_days() == Decimal("2.5")
