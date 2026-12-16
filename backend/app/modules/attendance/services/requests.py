"""What corrections and overtime requests share (D-104): the days they may be for, and that each day
has one open request of a kind. Who may read one, and its way through the approval engine, is
`approvals`' (`EmployeeRequestService`).
"""

import uuid
from datetime import date, timedelta
from typing import ClassVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals.interface import OPEN_STATUSES, EmployeeRequestService
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import AttendanceRequest
from app.modules.attendance.permissions import VIEW
from app.modules.attendance.schemas.requests import AttendanceRequestCancel
from app.modules.attendance.services.attendance_settings import settings_of
from app.modules.attendance.services.record_keeping import lock_employee
from app.shared.repositories.records import RecordRepository


class RequestService[ModelT: AttendanceRequest](EmployeeRequestService[ModelT]):
    view_permission = VIEW
    unavailable: ClassVar[AppError] = attendance_error(AttendanceError.APPROVAL_UNAVAILABLE)

    @staticmethod
    async def lock(session: AsyncSession, employee_id: uuid.UUID) -> None:
        await lock_employee(session, employee_id)

    async def cancel(self, request_id: uuid.UUID, payload: AttendanceRequestCancel) -> ModelT:
        """Once returned, or in review where its workflow allows it."""
        request = await self._to_change(request_id, payload.version)
        return await self._cancel(request, payload.comment)

    async def _check_day(self, employee_id: uuid.UUID, on: date, *, ahead: timedelta) -> None:
        """Not longer ago than the organization allows, and no other request open for it."""
        today = await self._today()
        settings = await settings_of(self.session, self.organization_id)
        earliest, latest = today - timedelta(days=settings.correction_days), today + ahead
        if not earliest <= on <= latest:
            bounds = {"min": earliest.isoformat(), "max": latest.isoformat()}
            detail = field_detail("work_date", FieldErrorCode.OUT_OF_RANGE, bounds)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        await check_none_open(self.records, employee_id, on)


async def check_none_open[ModelT: AttendanceRequest](
    requests: RecordRepository[ModelT], employee_id: uuid.UUID, on: date
) -> None:
    """None of the kind for the day still waits to be decided."""
    request = requests.model
    of_day = (request.employee_id == employee_id, request.work_date == on)
    if await requests.any(*of_day, request.status.in_(OPEN_STATUSES)):
        raise attendance_error(AttendanceError.REQUEST_OPEN)
