"""Read models of corrections and overtime requests (D-104), with a fixed number of queries per
page."""

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.attendance.models import (
    CORRECTION,
    OVERTIME,
    AttendanceCorrection,
    AttendanceRequest,
    OvertimeRequest,
)
from app.modules.attendance.repositories.requests import CorrectionStays
from app.modules.attendance.schemas.days import AttendanceDay
from app.modules.attendance.schemas.requests import (
    AttendanceCorrectionListItem,
    AttendanceCorrectionRead,
    CorrectedStayRead,
    OvertimeRequestListItem,
    OvertimeRequestRead,
)
from app.modules.attendance.services.assignment_views import locations_of
from app.modules.attendance.services.day_views import DayViews
from app.modules.attendance.services.days import attendance_days
from app.modules.employees.interface import EmployeeSummary, employees_in
from app.shared.schemas.period import Period
from app.shared.services.scope import DataScope, OrgScope


class RequestViews:
    """Of requests the caller may already see."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.scope = OrgScope(organization_id, DataScope.ORGANIZATION)
        self.stays = CorrectionStays(session, organization_id)

    async def corrections(
        self, corrections: Sequence[AttendanceCorrection]
    ) -> list[AttendanceCorrectionListItem]:
        employees = await self._employees(corrections)
        stays = await self.stays.of([each.id for each in corrections])
        places = {stay.business_location_id for of_one in stays.values() for stay in of_one}
        locations = await locations_of(self.session, self.organization_id, places)
        return [
            AttendanceCorrectionListItem.model_validate(
                _fields(each, employees)
                | {
                    "origin": each.origin,
                    "stays": [
                        CorrectedStayRead.model_validate(
                            {
                                "check_in_at": stay.check_in_at,
                                "check_out_at": stay.check_out_at,
                                "work_mode": stay.work_mode,
                                "business_location": locations.get(stay.business_location_id),
                            }
                        )
                        for stay in stays[each.id]
                    ],
                }
            )
            for each in corrections
        ]

    async def overtime(self, requests: Sequence[OvertimeRequest]) -> list[OvertimeRequestListItem]:
        employees = await self._employees(requests)
        return [
            OvertimeRequestListItem.model_validate(
                _fields(each, employees) | {"minutes": each.minutes}
            )
            for each in requests
        ]

    async def correction(self, correction: AttendanceCorrection) -> AttendanceCorrectionRead:
        [item] = await self.corrections([correction])
        replaced = await self.stays.replaced_by(correction.id)
        views = DayViews(self.session, self.organization_id)
        return AttendanceCorrectionRead(
            **item.model_dump(),
            day=await self._day(correction),
            replaced_stays=await views.stays(replaced),
            approval=await self._approval(CORRECTION, correction.id),
        )

    async def overtime_request(self, request: OvertimeRequest) -> OvertimeRequestRead:
        [item] = await self.overtime([request])
        return OvertimeRequestRead(
            **item.model_dump(),
            day=await self._day(request),
            approval=await self._approval(OVERTIME, request.id),
        )

    async def _employees(
        self, requests: Sequence[AttendanceRequest]
    ) -> dict[uuid.UUID, EmployeeSummary]:
        ids = {each.employee_id for each in requests}
        employed = await employees_in(self.session, self.scope, ids)
        return {employee_id: each.summary for employee_id, each in employed.items()}

    async def _day(self, request: AttendanceRequest) -> AttendanceDay | None:
        period = Period(request.work_date, request.work_date)
        read = await attendance_days(self.session, self.scope, request.employee_id, period)
        return read.days[0] if read.days else None

    async def _approval(self, entity_type: str, request_id: uuid.UUID) -> RecordApproval | None:
        state = await current_approval(self.session, self.organization_id, entity_type, request_id)
        return RecordApproval.model_validate(state) if state is not None else None


def _fields(
    request: AttendanceCorrection | OvertimeRequest, employees: dict[uuid.UUID, EmployeeSummary]
) -> dict[str, Any]:
    """What both show in a list."""
    return {
        "id": request.id,
        "employee": employees[request.employee_id],
        "number": request.number,
        "work_date": request.work_date,
        "reason": request.reason,
        "status": request.status,
        "decided_at": request.decided_at,
        "version": request.version,
        "created_at": request.created_at,
        "updated_at": request.updated_at,
    }
