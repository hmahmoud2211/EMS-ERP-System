"""Queries for recorded days and their stays (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from datetime import date, datetime

from sqlalchemy import func, or_, select, tuple_
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import InstanceStatus
from app.modules.attendance.models import AttendanceRecord, OvertimeRequest, Stay


class AttendanceRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def record(self, employee_id: uuid.UUID, on: date) -> AttendanceRecord | None:
        found = await self.records([employee_id], on, on)
        return found[0] if found else None

    async def records(
        self, employee_ids: Collection[uuid.UUID], first: date, last: date
    ) -> Sequence[AttendanceRecord]:
        """Their recorded days, with fresh values, in order."""
        statement = (
            select(AttendanceRecord)
            .where(
                AttendanceRecord.organization_id == self.organization_id,
                AttendanceRecord.employee_id.in_(employee_ids),
                AttendanceRecord.work_date.between(first, last),
            )
            .order_by(AttendanceRecord.employee_id, AttendanceRecord.work_date)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalars().all()

    async def stays(self, record_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, list[Stay]]:
        """Those that count, by record, in order of time."""
        if not record_ids:
            return defaultdict(list)
        statement = (
            select(Stay)
            .where(
                Stay.organization_id == self.organization_id,
                Stay.attendance_record_id.in_(record_ids),
                Stay.replaced_by_id.is_(None),
            )
            .order_by(Stay.check_in_at)
            .execution_options(populate_existing=True)
        )
        by_record: dict[uuid.UUID, list[Stay]] = defaultdict(list)
        for stay in (await self.session.execute(statement)).scalars():
            by_record[stay.attendance_record_id].append(stay)
        return by_record

    async def last_stay(self, employee_id: uuid.UUID) -> Stay | None:
        """The one that began last, of those that count."""
        statement = (
            select(Stay)
            .where(
                Stay.organization_id == self.organization_id,
                Stay.employee_id == employee_id,
                Stay.replaced_by_id.is_(None),
            )
            .order_by(Stay.check_in_at.desc())
            .limit(1)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def stays_meeting(
        self, employee_id: uuid.UUID, start: datetime, end: datetime, *, except_on: date
    ) -> bool:
        """Whether a stay that counts, of another day than `except_on`, shares any of the time. One
        without an end is taken to last for as long as it could have."""
        until = func.coalesce(Stay.check_out_at, AttendanceRecord.closes_at)
        statement = (
            select(Stay.id)
            .join(AttendanceRecord, AttendanceRecord.id == Stay.attendance_record_id)
            .where(
                Stay.organization_id == self.organization_id,
                Stay.employee_id == employee_id,
                Stay.replaced_by_id.is_(None),
                AttendanceRecord.work_date != except_on,
                Stay.check_in_at < end,
                until > start,
                or_(Stay.check_out_at.is_not(None), AttendanceRecord.closed_at.is_(None)),
            )
            .limit(1)
        )
        return (await self.session.execute(statement)).scalar_one_or_none() is not None

    async def overtime(
        self, days: Collection[tuple[uuid.UUID, date]]
    ) -> dict[tuple[uuid.UUID, date], int]:
        """The minutes approved for each employee and day, whatever was worked."""
        if not days:
            return {}
        statement = (
            select(
                OvertimeRequest.employee_id,
                OvertimeRequest.work_date,
                func.sum(OvertimeRequest.minutes),
            )
            .where(
                OvertimeRequest.organization_id == self.organization_id,
                tuple_(OvertimeRequest.employee_id, OvertimeRequest.work_date).in_(days),
                OvertimeRequest.status == InstanceStatus.APPROVED,
            )
            .group_by(OvertimeRequest.employee_id, OvertimeRequest.work_date)
        )
        return {
            (employee_id, on): int(minutes)
            for employee_id, on, minutes in await self.session.execute(statement)
        }
