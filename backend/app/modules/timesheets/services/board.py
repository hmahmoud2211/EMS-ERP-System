"""Who sent the sheet of a week, and who didn't (D-109)."""

import uuid
from collections.abc import Mapping
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import Employment, employed_page
from app.modules.timesheets.enums import TimesheetStatus
from app.modules.timesheets.models import Timesheet
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.modules.timesheets.schemas.sheets import TimesheetBoardItem, TimesheetSummary
from app.modules.timesheets.services.setup import week_start_of
from app.modules.timesheets.weeks import week_of
from app.shared.services.query import ListQuery, Page
from app.shared.services.scope import OrgScope


async def board(
    session: AsyncSession, scope: OrgScope, query: ListQuery, day: date, *, missing: bool
) -> tuple[Page[Employment], list[TimesheetBoardItem]]:
    """Everyone in reach who was employed on any day of the week, or only those whose sheet is
    `missing`."""
    week = week_of(day, await week_start_of(session, scope.organization_id))
    sheets = TimesheetRepository(session, scope.organization_id)
    senders = sheets.senders(week.start) if missing else None
    page = await employed_page(session, scope, query, week.start, week.end, but=senders)
    sent = await sheets.sent_for([each.summary.id for each in page.items], week.start)
    minutes = await sheets.minutes([each.id for each in sent.values()])
    return page, [
        TimesheetBoardItem(
            employee=each.summary, timesheet=_summary(sent.get(each.summary.id), minutes)
        )
        for each in page.items
    ]


def _summary(sheet: Timesheet | None, minutes: Mapping[uuid.UUID, int]) -> TimesheetSummary | None:
    """A returned one may have been emptied since."""
    if sheet is None:
        return None
    return TimesheetSummary(
        id=sheet.id,
        number=sheet.number,
        status=TimesheetStatus(sheet.status),
        minutes=minutes.get(sheet.id, 0),
    )
