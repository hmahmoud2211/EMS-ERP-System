"""Overtime requests (D-104): for a day to come, or one that has passed.

What counts in the end is what was approved, as far as it was worked beyond the plan. Once the day
is closed, nobody asks for more than that.
"""

import uuid
from datetime import date, timedelta
from decimal import Decimal
from typing import Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals.interface import InstanceStatus
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.models import OVERTIME, OvertimeRequest
from app.modules.attendance.repositories.records import AttendanceRepository
from app.modules.attendance.schemas.requests import OvertimeRequestCreate, OvertimeRequestResubmit
from app.modules.attendance.services.numbers import OVERTIME_NUMBERS
from app.modules.attendance.services.plans import plans
from app.modules.attendance.services.requests import RequestService
from app.modules.employees.interface import employees_in
from app.shared.schemas.period import Period
from app.shared.services.approvables import FactValue
from app.shared.services.scope import DataScope, OrgScope

_AHEAD: Final = timedelta(days=31)


class OvertimeService(RequestService[OvertimeRequest]):
    model = OvertimeRequest
    entity_type = OVERTIME
    numbers = OVERTIME_NUMBERS

    async def create(self, payload: OvertimeRequestCreate) -> OvertimeRequest:
        employee_id = await self._employee()
        await self._check_day(employee_id, payload.work_date, ahead=_AHEAD)
        facts = await self._facts(employee_id, payload.work_date, payload.minutes)
        kind = await self._chosen(payload.request_type_id)
        request = OvertimeRequest(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            employee_id=employee_id,
            number=await self._number(),
            work_date=payload.work_date,
            minutes=payload.minutes,
            reason=payload.reason,
            status=InstanceStatus.IN_REVIEW,
        )
        self.session.add(request)
        await self.session.flush()
        return await self._submit(request, kind, facts)

    async def resubmit(
        self, request_id: uuid.UUID, payload: OvertimeRequestResubmit
    ) -> OvertimeRequest:
        """A returned one, for other minutes or with a better reason. Its day stays the same."""
        request = await self._to_change(request_id, payload.version)
        facts = await self._facts(request.employee_id, request.work_date, payload.minutes)
        request.minutes = payload.minutes
        request.reason = payload.reason
        return await self._resubmit(request, facts)

    async def _facts(self, employee_id: uuid.UUID, on: date, minutes: int) -> dict[str, FactValue]:
        """How much, and on what kind of day, for the workflow. Checks them first."""
        scope = OrgScope(self.organization_id, DataScope.ORGANIZATION)
        employed = await employees_in(self.session, scope, [employee_id])
        planned = await plans(self.session, self.organization_id, employed, Period(on, on))
        if not planned.get(employee_id):
            raise attendance_error(AttendanceError.NOT_EMPLOYED)
        await self._check_worked(employee_id, on, minutes)
        return {"minutes": Decimal(minutes), "day_kind": planned[employee_id][0].kind}

    async def _check_worked(self, employee_id: uuid.UUID, on: date, minutes: int) -> None:
        repository = AttendanceRepository(self.session, self.organization_id)
        record = await repository.record(employee_id, on)
        if record is None or record.closed_at is None:
            return
        approved = await repository.overtime([(employee_id, on)])
        left = max(0, record.extra_minutes - approved.get((employee_id, on), 0))
        if minutes > left:
            detail = field_detail("minutes", FieldErrorCode.OUT_OF_RANGE, {"max": left})
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
