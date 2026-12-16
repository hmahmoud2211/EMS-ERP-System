"""Queries for the days employees are excused from (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.enums import DayPart
from app.modules.attendance.models import TimeOff
from app.shared.schemas.period import Period


class TimeOffRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def days(
        self, employee_ids: Collection[uuid.UUID], period: Period
    ) -> dict[uuid.UUID, dict[date, DayPart]]:
        """By employee and day. Both halves, from two records, make a whole day."""
        if not employee_ids:
            return {}
        statement = select(TimeOff.employee_id, TimeOff.work_date, TimeOff.part).where(
            TimeOff.organization_id == self.organization_id,
            TimeOff.employee_id.in_(employee_ids),
            TimeOff.work_date.between(period.start, period.end),
        )
        days: dict[uuid.UUID, dict[date, DayPart]] = defaultdict(dict)
        for employee_id, on, part in await self.session.execute(statement):
            of_employee = days[employee_id]
            of_employee[on] = DayPart.FULL if on in of_employee else DayPart(part)
        return days

    async def of(self, source_type: str, source_id: uuid.UUID) -> Sequence[TimeOff]:
        """What one record excuses them from."""
        statement = select(TimeOff).where(
            TimeOff.organization_id == self.organization_id,
            TimeOff.source_type == source_type,
            TimeOff.source_id == source_id,
        )
        return (await self.session.execute(statement)).scalars().all()
