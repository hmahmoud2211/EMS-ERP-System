"""Who works which schedule, and from when to when (D-103)."""

import uuid
from typing import Any, ClassVar, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import ScheduleAssignment, WorkSchedule
from app.modules.attendance.schemas.assignments import (
    ScheduleAssignmentCreate,
    ScheduleAssignmentUpdate,
)
from app.modules.attendance.services.assignments import AssignmentService, check_days
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck, apply, found, merged
from app.shared.services.versioning import ensure_version

_DAYS: Final = ("starts_on", "ends_on")


class ScheduleAssignmentService(AssignmentService[ScheduleAssignment]):
    model = ScheduleAssignment
    terms: ClassVar[tuple[str, ...]] = ("work_schedule_id", "cycle_offset", "business_location_id")

    async def assign(self, payload: ScheduleAssignmentCreate) -> list[ScheduleAssignment]:
        check_days(payload.starts_on, payload.ends_on)
        await self._start(payload.business_location_id)
        schedule = await self._schedule(payload.work_schedule_id)
        checks = ReferenceCheck()
        checks.check("work_schedule_id", schedule)
        await self._check_location(checks, payload.business_location_id)
        await self._check_employees(checks, payload.employee_ids)
        checks.raise_if_any()
        _check_offset(found(schedule), payload.cycle_offset)
        terms = payload.model_dump(include=set(self.terms))
        return await self._give(payload.employee_ids, payload.starts_on, payload.ends_on, terms)

    async def update(
        self, assignment_id: uuid.UUID, payload: ScheduleAssignmentUpdate
    ) -> ScheduleAssignment:
        """For corrections, and to end it. Here nothing gives way: `409` for days the employee has
        another schedule on."""
        changes = payload.changes()
        await self._start(changes.get("business_location_id"))
        assignment = found(await self.records.get(assignment_id))
        ensure_version(assignment.version, payload.version)
        location_id = changes.get("business_location_id")
        if location_id != assignment.business_location_id:
            checks = ReferenceCheck()
            await self._check_location(checks, location_id)
            checks.raise_if_any()
        if "cycle_offset" in changes:
            schedule = found(await self._schedule(assignment.work_schedule_id))
            _check_offset(schedule, changes["cycle_offset"])
        await self._check_free(assignment, merged(assignment, changes, *_DAYS))
        apply(assignment, changes)
        await self.session.commit()
        return found(await self.records.get(assignment_id))

    async def _schedule(self, schedule_id: uuid.UUID) -> WorkSchedule | None:
        return await RecordRepository(self.session, WorkSchedule, self.organization_id).get(
            schedule_id
        )

    async def _check_free(self, assignment: ScheduleAssignment, days: dict[str, Any]) -> None:
        first, last = days["starts_on"], days["ends_on"]
        check_days(first, last)
        given = await self.schedules.given(self.model, [assignment.employee_id], first, last)
        if any(each.id != assignment.id for each in given):
            raise attendance_error(AttendanceError.ASSIGNMENT_OVERLAP)


def _check_offset(schedule: WorkSchedule, offset: int) -> None:
    latest = 0 if schedule.is_weekly else schedule.cycle_days - 1
    if offset > latest:
        detail = field_detail("cycle_offset", FieldErrorCode.OUT_OF_RANGE, {"max": latest})
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
