"""What the closing job looks for, in every organization (D-104). Never commits (Rule §11)."""

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import AttendanceRecord, AttendanceSettings


@dataclass(frozen=True, slots=True)
class DueDay:
    organization_id: uuid.UUID
    employee_id: uuid.UUID
    work_date: date


async def due_days(session: AsyncSession, now: datetime, limit: int) -> Sequence[DueDay]:
    """Recorded days that nobody can check out of any more, and that aren't closed."""
    columns = (
        AttendanceRecord.organization_id,
        AttendanceRecord.employee_id,
        AttendanceRecord.work_date,
    )
    statement = (
        select(*columns)
        .where(AttendanceRecord.closed_at.is_(None), AttendanceRecord.closes_at <= now)
        .order_by(AttendanceRecord.closes_at, AttendanceRecord.id)
        .limit(limit)
    )
    return [DueDay(*row) for row in await session.execute(statement)]


async def absence_starts(session: AsyncSession) -> dict[uuid.UUID, date]:
    """The first day whose absences are recorded, in each organization that has chosen one."""
    statement = select(AttendanceSettings.organization_id, AttendanceSettings.absences_from).where(
        AttendanceSettings.absences_from.is_not(None)
    )
    rows = await session.execute(statement.order_by(AttendanceSettings.organization_id))
    return {organization_id: start for organization_id, start in rows if start is not None}
