"""Queries for schedules, their days, and who has them (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.enums import WorkMode
from app.modules.attendance.models import AssignedDays, Shift, WorkSchedule, WorkScheduleDay
from app.modules.attendance.plan import ScheduledShift


class ScheduleRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def shifts_of(
        self, schedule_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, dict[int, ScheduledShift]]:
        """What each schedule has on the days of its cycle that are worked, in order."""
        statement = (
            select(WorkScheduleDay, Shift)
            .join(Shift, Shift.id == WorkScheduleDay.shift_id)
            .where(
                WorkScheduleDay.organization_id == self.organization_id,
                WorkScheduleDay.work_schedule_id.in_(schedule_ids),
            )
            .order_by(WorkScheduleDay.work_schedule_id, WorkScheduleDay.day)
        )
        by_schedule: dict[uuid.UUID, dict[int, ScheduledShift]] = defaultdict(dict)
        for day, shift in await self.session.execute(statement):
            scheduled = ScheduledShift(day.day, shift, WorkMode(day.work_mode))
            by_schedule[day.work_schedule_id][day.day] = scheduled
        return by_schedule

    async def days(self, schedule_id: uuid.UUID) -> Sequence[WorkScheduleDay]:
        statement = select(WorkScheduleDay).where(
            WorkScheduleDay.organization_id == self.organization_id,
            WorkScheduleDay.work_schedule_id == schedule_id,
        )
        return (await self.session.execute(statement)).scalars().all()

    async def using(self, shift_id: uuid.UUID) -> Sequence[WorkSchedule]:
        """The schedules that have the shift on any day."""
        having = select(WorkScheduleDay.work_schedule_id).where(
            WorkScheduleDay.organization_id == self.organization_id,
            WorkScheduleDay.shift_id == shift_id,
        )
        statement = select(WorkSchedule).where(
            WorkSchedule.organization_id == self.organization_id, WorkSchedule.id.in_(having)
        )
        return (await self.session.execute(statement.order_by(WorkSchedule.code))).scalars().all()

    async def given[ModelT: AssignedDays](
        self,
        model: type[ModelT],
        employee_ids: Collection[uuid.UUID],
        first: date,
        last: date | None,
    ) -> Sequence[ModelT]:
        """What the employees have on any day from `first` to `last`, or from `first` on."""
        conditions: list[Any] = [
            model.organization_id == self.organization_id,
            model.employee_id.in_(employee_ids),
            model.ends_on.is_(None) | (model.ends_on >= first),
        ]
        if last is not None:
            conditions.append(model.starts_on <= last)
        statement = select(model).where(*conditions).order_by(model.employee_id, model.starts_on)
        statement = statement.execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalars().all()
