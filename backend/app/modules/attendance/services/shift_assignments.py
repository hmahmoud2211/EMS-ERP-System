"""Another shift, or a day off, for some days (D-103): to cover for somebody, swap days, or work on
a holiday. To change one, give another: it takes its place."""

from typing import ClassVar

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.attendance.enums import WorkMode
from app.modules.attendance.models import Shift, ShiftAssignment
from app.modules.attendance.models.assignments import SHIFT_MAX_DAYS
from app.modules.attendance.schemas.assignments import ShiftAssignmentCreate
from app.modules.attendance.services.assignments import AssignmentService, check_days
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck


class ShiftAssignmentService(AssignmentService[ShiftAssignment]):
    model = ShiftAssignment
    terms: ClassVar[tuple[str, ...]] = ("shift_id", "work_mode", "business_location_id")

    async def assign(self, payload: ShiftAssignmentCreate) -> list[ShiftAssignment]:
        check_days(payload.starts_on, payload.ends_on, SHIFT_MAX_DAYS)
        terms = payload.model_dump(include=set(self.terms))
        if payload.shift_id is not None and payload.work_mode is None:
            terms["work_mode"] = WorkMode.OFFICE
        _check_terms(payload)
        await self._start(payload.business_location_id)
        checks = ReferenceCheck()
        if payload.shift_id is not None:
            shifts = RecordRepository(self.session, Shift, self.organization_id)
            checks.check("shift_id", await shifts.get(payload.shift_id))
        await self._check_location(checks, payload.business_location_id)
        await self._check_employees(checks, payload.employee_ids)
        checks.raise_if_any()
        return await self._give(payload.employee_ids, payload.starts_on, payload.ends_on, terms)


def _check_terms(payload: ShiftAssignmentCreate) -> None:
    """A day off is worked nowhere, and a remote one at no location."""
    off = payload.shift_id is None
    wrong = {
        "work_mode": off and payload.work_mode is not None,
        "business_location_id": payload.business_location_id is not None
        and (off or payload.work_mode is WorkMode.REMOTE),
    }
    details = [field_detail(name, FieldErrorCode.INVALID_CHOICE) for name in wrong if wrong[name]]
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
