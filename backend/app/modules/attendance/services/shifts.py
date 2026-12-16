"""Shifts: the hours an organization works (D-103).

Changing the hours of one changes every schedule that has it, so they are checked again. What was
recorded for a day keeps the hours it had then (P3-05). For new hours from a given day, there is a
new shift in a new schedule.
"""

import uuid
from collections.abc import Mapping
from datetime import time
from typing import Any, ClassVar, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import Shift
from app.modules.attendance.repositories.schedules import ScheduleRepository
from app.modules.attendance.services.setup import SetupService, lock_setup, overlapping_days

_CLOCKS: Final = ("start_time", "end_time")


class ShiftService(SetupService[Shift]):
    model = Shift
    constraints: ClassVar[Mapping[str, str]] = {"uq_shifts_organization_id_code": "code"}

    async def _write(self, record: Shift, changes: Mapping[str, Any]) -> None:
        await lock_setup(self.session, record.organization_id)
        hours = {name: time.fromisoformat(changes[name]) for name in _CLOCKS if name in changes}
        await super()._write(record, {**changes, **hours})
        if record.break_minutes >= record.duration_minutes:
            bounds = {"max": record.duration_minutes - 1}
            detail = field_detail("break_minutes", FieldErrorCode.OUT_OF_RANGE, bounds)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if hours:
            await self._check_schedules(record.id)

    async def _check_schedules(self, shift_id: uuid.UUID) -> None:
        repository = ScheduleRepository(self.session, self.access.organization_id)
        schedules = await repository.using(shift_id)
        days = await repository.shifts_of([schedule.id for schedule in schedules])
        if any(overlapping_days(schedule, days[schedule.id]) for schedule in schedules):
            raise attendance_error(AttendanceError.SHIFTS_OVERLAP)
