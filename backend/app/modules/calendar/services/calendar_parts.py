"""A work calendar's week and branches: the child rows a request's lists replace (D-093)."""

import uuid
from collections.abc import Collection, Sequence
from datetime import time
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.calendar.models import WorkCalendarBranch, WorkCalendarDay
from app.modules.calendar.repositories.work_calendars import WorkCalendarRepository
from app.modules.calendar.schemas.work_calendars import WorkingHours
from app.modules.organizations.interface import Branch, find_all
from app.shared.services.records import ReferenceCheck, apply

_HOURS: Final = ("start_time", "end_time")


def check_week(days: Sequence[WorkingHours]) -> None:
    """Each weekday once, and each day ends after it starts."""
    details: list[ErrorDetail] = []
    seen: set[int] = set()
    for index, day in enumerate(days):
        if day.weekday in seen:
            details.append(field_detail(f"days.{index}.weekday", FieldErrorCode.NOT_UNIQUE))
        seen.add(day.weekday)
        if day.end_time <= day.start_time:
            bounds = {"after": day.start_time}
            details.append(
                field_detail(f"days.{index}.end_time", FieldErrorCode.OUT_OF_RANGE, bounds)
            )
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)


class CalendarParts:
    def __init__(
        self, session: AsyncSession, organization_id: uuid.UUID, calendar_id: uuid.UUID
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.calendar_id = calendar_id
        self.repository = WorkCalendarRepository(session, organization_id)

    async def set_week(self, days: Sequence[WorkingHours]) -> None:
        rows = (await self.repository.days([self.calendar_id])).get(self.calendar_id, [])
        current = {row.weekday: row for row in rows}
        for day in days:
            hours = {name: time.fromisoformat(getattr(day, name)) for name in _HOURS}
            if (worked := current.pop(day.weekday, None)) is not None:
                apply(worked, hours)
            else:
                self.repository.add(
                    WorkCalendarDay(
                        organization_id=self.organization_id,
                        work_calendar_id=self.calendar_id,
                        weekday=day.weekday,
                        **hours,
                    )
                )
        for day_off in current.values():
            await self.session.delete(day_off)

    async def set_branches(self, branch_ids: Sequence[uuid.UUID]) -> None:
        rows = (await self.repository.branches([self.calendar_id])).get(self.calendar_id, [])
        current = {row.branch_id: row for row in rows}
        added = [branch_id for branch_id in dict.fromkeys(branch_ids) if branch_id not in current]
        await self._check(branch_ids, added)
        for branch_id in added:
            self.repository.add(
                WorkCalendarBranch(
                    organization_id=self.organization_id,
                    work_calendar_id=self.calendar_id,
                    branch_id=branch_id,
                )
            )
        for branch_id in current.keys() - set(branch_ids):
            await self.session.delete(current[branch_id])

    async def _check(self, branch_ids: Sequence[uuid.UUID], added: Collection[uuid.UUID]) -> None:
        """Each new branch is an active one of the organization, and uses no other calendar."""
        if not added:
            return
        branches = await find_all(self.session, self.organization_id, Branch, added)
        taken = await self.repository.branches_taken(added)
        references, conflicts = ReferenceCheck(), []
        for index, branch_id in enumerate(branch_ids):
            if branch_id not in added:
                continue
            references.check(f"branch_ids.{index}", branches.get(branch_id))
            if branch_id in taken:
                field = f"branch_ids.{index}"
                conflicts.append(field_detail(field, FieldErrorCode.NOT_UNIQUE))
        references.raise_if_any()
        if conflicts:
            raise AppError(ErrorCode.DUPLICATE_RECORD, details=conflicts)
