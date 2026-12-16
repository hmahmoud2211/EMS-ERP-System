"""Attendance that HR enters (D-104), such as for somebody without a phone. It counts at once, and
is kept as a correction like any other."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.approvals.interface import InstanceStatus
from app.modules.attendance.enums import CorrectionOrigin
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import AttendanceCorrection
from app.modules.attendance.repositories.requests import RequestRepository
from app.modules.attendance.schemas.requests import AttendanceEntryCreate
from app.modules.attendance.services.corrected_days import CorrectedDay
from app.modules.attendance.services.corrections import add_correction, new_correction
from app.modules.attendance.services.record_keeping import lock_employee
from app.modules.employees.interface import employees_in, own_employee_id
from app.shared.services.records import found


class EntryService:
    def __init__(self, session: AsyncSession, access: AccessContext, now: datetime) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.now = now
        self.corrections = RequestRepository(session, AttendanceCorrection, self.organization_id)

    async def enter(self, payload: AttendanceEntryCreate) -> AttendanceCorrection:
        """Never one's own, and not over a request that somebody is still to decide."""
        employee_id = payload.employee_id
        await self._check_employee(employee_id)
        await lock_employee(self.session, employee_id)
        if await self.corrections.is_open(employee_id, payload.work_date):
            raise attendance_error(AttendanceError.REQUEST_OPEN)
        day = await CorrectedDay.of(
            self.session, self.organization_id, employee_id, payload.work_date, self.now
        )
        await day.check_over()
        await day.check(payload.stays)
        correction = new_correction(
            self.organization_id, employee_id, payload, CorrectionOrigin.ENTRY
        )
        correction.status = InstanceStatus.APPROVED
        correction.decided_at = self.now
        await add_correction(self.session, correction, payload.stays)
        await day.apply(correction)
        correction_id = correction.id
        await self.session.commit()
        return found(await self.corrections.get(correction_id))

    async def _check_employee(self, employee_id: uuid.UUID) -> None:
        if not await employees_in(self.session, self.access.scope, [employee_id]):
            detail = field_detail("employee_id", FieldErrorCode.INVALID_REFERENCE)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if employee_id == await own_employee_id(self.session, self.access):
            raise attendance_error(AttendanceError.OWN_ATTENDANCE)
