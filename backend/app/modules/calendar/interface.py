"""Public interface of `calendar`, the only part other modules may import (ARCHITECTURE §6.2).

- `work_schedule`: the work calendar a branch uses, from one date to another: which days are
  worked, with which hours, and how many there are. For attendance, leave, and service levels.
- `WorkSchedule`, `WorkDay`, `Holiday`, and `DayKind`: what it answers with.
"""

import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.calendar.enums import DayKind
from app.modules.calendar.repositories.work_calendars import WorkCalendarRepository
from app.modules.calendar.working_time import Holiday, WorkDay, WorkSchedule

__all__ = ["DayKind", "Holiday", "WorkDay", "WorkSchedule", "work_schedule"]


async def work_schedule(
    session: AsyncSession,
    organization_id: uuid.UUID,
    branch_id: uuid.UUID | None,
    start: date,
    end: date,
) -> WorkSchedule | None:
    """From `start` to `end`, both included, for the branch, or for the organization without one.
    None while the organization has no work calendar: a module that counts working days then
    refuses, rather than guess a working week."""
    repository = WorkCalendarRepository(session, organization_id)
    calendar = await repository.in_use(branch_id)
    if calendar is None:
        return None
    return await repository.schedule(calendar, start, end)
