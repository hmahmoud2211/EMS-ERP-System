"""Closing the days that are over (D-104), every hour and for every organization: one on which
somebody was recorded, once nobody can check out of it any more, and then the ones on which nobody
was (`absences`)."""

import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Final

from app.modules.attendance.permissions import MODULE_ID
from app.modules.attendance.repositories.due import due_days
from app.modules.attendance.services.absences import record_absences
from app.modules.attendance.services.attendance_settings import settings_of
from app.modules.attendance.services.record_keeping import RecordKeeper, lock_employees
from app.shared.services.jobs import JobContext, ScheduledJob

BATCH_SIZE: Final = 100


async def close_days(context: JobContext, now: datetime | None = None) -> int:
    """How many days it closed, absences among them."""
    now = now or datetime.now(UTC)
    return await _close_recorded(context, now) + await record_absences(context, now)


async def _close_recorded(context: JobContext, now: datetime) -> int:
    closed = 0
    while True:
        async with context.sessions() as session:
            due = await due_days(session, now, BATCH_SIZE)
            await lock_employees(session, {each.employee_id for each in due})
            keepers: dict[uuid.UUID, RecordKeeper] = {}
            for each in due:
                organization_id = each.organization_id
                if organization_id not in keepers:
                    settings = await settings_of(session, organization_id)
                    keepers[organization_id] = RecordKeeper(session, organization_id, settings, now)
                closed += await _close(keepers[organization_id], each.employee_id, each.work_date)
            await session.commit()
        if len(due) < BATCH_SIZE:
            return closed


async def _close(keeper: RecordKeeper, employee_id: uuid.UUID, on: date) -> bool:
    """Unless a check-in, or another run of the job, came first."""
    recorded = await keeper.recorded(employee_id, on)
    if recorded is None or recorded[0].closed_at is not None:
        return False
    if recorded[0].closes_at > keeper.now:
        return False
    await keeper.close(*recorded)
    return True


CLOSING_JOB: Final = ScheduledJob(f"{MODULE_ID}.close_days", timedelta(hours=1), close_days)
