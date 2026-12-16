"""Public interface of `attendance`, the only part other modules may import (ARCHITECTURE §6.2).

- `planned_days`: what employees would work, day by day, whatever time off they have: by their
  shifts, their schedule, or the work calendar of their branch. Leave is counted from it (D-107).
- `PlannedDay`: one of those days, with the `DayKind` of `calendar`.
- `excuse`: the days another module's record, a `TimeOffSource`, excuses an employee from, whole or
  in part (`DayPart`). It replaces what was said of that record, and counts recorded days again.
"""

import uuid
from collections.abc import Mapping

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.enums import DayPart
from app.modules.attendance.plan import PlannedDay
from app.modules.attendance.services.plans import plans
from app.modules.attendance.services.time_off import TimeOffSource, excuse
from app.modules.employees.interface import Employment
from app.shared.schemas.period import Period

__all__ = ["DayPart", "PlannedDay", "TimeOffSource", "excuse", "planned_days"]


async def planned_days(
    session: AsyncSession,
    organization_id: uuid.UUID,
    employed: Mapping[uuid.UUID, Employment],
    period: Period,
) -> dict[uuid.UUID, list[PlannedDay]]:
    """Of each employee, for the days of the period they are employed."""
    return await plans(session, organization_id, employed, period, with_time_off=False)
