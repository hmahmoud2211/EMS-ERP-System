"""Work schedules: which shift is worked on each day of a week, or of a longer cycle (D-103)."""

import uuid
from collections.abc import Collection, Mapping, Sequence
from datetime import UTC, datetime
from typing import Any, ClassVar, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.attendance.enums import WorkMode
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import Shift, WorkSchedule, WorkScheduleDay
from app.modules.attendance.models.schedules import DAYS_IN_WEEK
from app.modules.attendance.repositories.schedules import ScheduleRepository
from app.modules.attendance.schemas.work_schedules import (
    ScheduledDayRead,
    WorkScheduleListItem,
    WorkScheduleRead,
)
from app.modules.attendance.services.setup import SetupService, lock_setup, overlapping_days
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck, apply

_DAYS: Final = "days"
_CYCLE: Final = frozenset({"cycle_days", "cycle_starts_on", _DAYS})


class WorkScheduleService(SetupService[WorkSchedule]):
    model = WorkSchedule
    constraints: ClassVar[Mapping[str, str]] = {"uq_work_schedules_organization_id_code": "code"}

    async def read(self, schedule: WorkSchedule) -> WorkScheduleRead:
        days = await self._repository.shifts_of([schedule.id])
        return WorkScheduleRead(
            **WorkScheduleListItem.model_validate(schedule).model_dump(),
            days=[ScheduledDayRead.model_validate(day) for day in days[schedule.id].values()],
            created_at=schedule.created_at,
            updated_at=schedule.updated_at,
        )

    @property
    def _repository(self) -> ScheduleRepository:
        return ScheduleRepository(self.session, self.access.organization_id)

    async def _write(self, record: WorkSchedule, changes: Mapping[str, Any]) -> None:
        await lock_setup(self.session, record.organization_id)
        days: Sequence[Mapping[str, Any]] | None = changes.get(_DAYS)
        own = {name: value for name, value in changes.items() if name != _DAYS}
        _check_weekly(record, own)
        if days is not None:
            # Its days are rows of their own: touching the schedule bumps its version as well.
            own["updated_at"] = datetime.now(UTC)
        await super()._write(record, own)
        if days is not None:
            await self._set_days(record, days)
        if _CYCLE & changes.keys():
            await self._check_cycle(record, days)

    async def _set_days(self, schedule: WorkSchedule, days: Sequence[Mapping[str, Any]]) -> None:
        current = {row.day: row for row in await self._repository.days(schedule.id)}
        _check_days(schedule, days)
        await self._check_shifts(days, {row.shift_id for row in current.values()})
        for day in days:
            # An update has only what was sent, so a mode left out isn't there.
            mode = day.get("work_mode", WorkMode.OFFICE)
            values = {"shift_id": day["shift_id"], "work_mode": mode}
            row = current.pop(day["day"], None)
            if row is None:
                row = WorkScheduleDay(
                    organization_id=schedule.organization_id,
                    work_schedule_id=schedule.id,
                    day=day["day"],
                )
                self.session.add(row)
            apply(row, values)
        for off in current.values():
            await self.session.delete(off)
        await self.session.flush()

    async def _check_shifts(
        self, days: Sequence[Mapping[str, Any]], kept: Collection[uuid.UUID]
    ) -> None:
        """A newly chosen shift is an active one of the organization."""
        shifts = RecordRepository(self.session, Shift, self.access.organization_id)
        found = await shifts.among({day["shift_id"] for day in days})
        references = ReferenceCheck()
        for index, day in enumerate(days):
            if day["shift_id"] not in kept:
                references.check(f"days.{index}.shift_id", found.get(day["shift_id"]))
        references.raise_if_any()

    async def _check_cycle(
        self, schedule: WorkSchedule, sent: Sequence[Mapping[str, Any]] | None
    ) -> None:
        """Its days are within the cycle, and no shift begins before the last one has ended."""
        days = (await self._repository.shifts_of([schedule.id]))[schedule.id]
        if (last := max(days)) > schedule.cycle_days:
            detail = field_detail("cycle_days", FieldErrorCode.OUT_OF_RANGE, {"min": last})
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if overlapping := overlapping_days(schedule, days):
            places = {day["day"]: index for index, day in enumerate(sent or ())}
            details = [
                field_detail(f"days.{places[day]}.shift_id", FieldErrorCode.OUT_OF_RANGE)
                for day in overlapping
                if day in places
            ]
            raise attendance_error(AttendanceError.SHIFTS_OVERLAP, details)


def _check_weekly(schedule: WorkSchedule, changes: Mapping[str, Any]) -> None:
    """Without a day 1 it repeats weekly, and a week has seven days."""
    starts_on = changes.get("cycle_starts_on", schedule.cycle_starts_on)
    if starts_on is None and changes.get("cycle_days", schedule.cycle_days) != DAYS_IN_WEEK:
        detail = field_detail("cycle_starts_on", FieldErrorCode.REQUIRED)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])


def _check_days(schedule: WorkSchedule, days: Sequence[Mapping[str, Any]]) -> None:
    """Each day once, and within the cycle."""
    details: list[ErrorDetail] = []
    seen: set[int] = set()
    for index, day in enumerate(days):
        field = f"days.{index}.day"
        if day["day"] > schedule.cycle_days:
            bounds = {"max": schedule.cycle_days}
            details.append(field_detail(field, FieldErrorCode.OUT_OF_RANGE, bounds))
        elif day["day"] in seen:
            details.append(field_detail(field, FieldErrorCode.NOT_UNIQUE))
        seen.add(day["day"])
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
