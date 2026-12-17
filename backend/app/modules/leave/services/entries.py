"""Leave that HR enters (D-107), such as for somebody who called in sick. It counts at once. What
the policy asks of whoever asks for leave doesn't apply; the balance does."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.approvals.interface import InstanceStatus
from app.modules.employees.interface import employees_in, own_employee_id
from app.modules.leave.enums import LeaveOrigin
from app.modules.leave.events import LEAVE_ENTERED, LeaveChanged
from app.modules.leave.exceptions import LeaveError, leave_error
from app.modules.leave.models import LeaveRequest
from app.modules.leave.schemas.requests import LeaveEntryCreate
from app.modules.leave.services.assessing import LeaveAssessor
from app.modules.leave.services.cases import case_of
from app.modules.leave.services.documents import set_documents
from app.modules.leave.services.numbers import LEAVE_NUMBERS
from app.modules.leave.services.requests import new_request
from app.modules.leave.services.setup import lock_employees
from app.modules.leave.services.taking import LeaveTaking
from app.modules.settings.interface import allocate_number
from app.shared.repositories.records import RecordRepository
from app.shared.services.outbox import emit
from app.shared.services.records import found


async def check_employee(
    session: AsyncSession, access: AccessContext, employee_id: uuid.UUID
) -> None:
    """In reach, and never oneself."""
    if not await employees_in(session, access.scope, [employee_id]):
        detail = field_detail("employee_id", FieldErrorCode.INVALID_REFERENCE)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    if employee_id == await own_employee_id(session, access):
        raise leave_error(LeaveError.OWN_LEAVE)


class LeaveEntryService:
    def __init__(self, session: AsyncSession, access: AccessContext, now: datetime) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.user_id = access.principal.user_id
        self.now = now

    async def enter(self, payload: LeaveEntryCreate) -> LeaveRequest:
        await check_employee(self.session, self.access, payload.employee_id)
        await lock_employees(self.session, [payload.employee_id])
        assessor = await LeaveAssessor.at(self.session, self.organization_id, self.now)
        case = await case_of(
            assessor, payload.employee_id, payload, has_document=bool(payload.file_ids)
        )
        assessment = await assessor.assess(case, asks=False)
        assessment.ensure()
        request = new_request(self.organization_id, case, LeaveOrigin.ENTRY, payload.reason)
        request.status, request.decided_at = InstanceStatus.APPROVED, self.now
        request.number = await allocate_number(
            self.session, LEAVE_NUMBERS, self.organization_id, assessor.clock.today
        )
        request.days = assessment.days
        self.session.add(request)
        await set_documents(self.session, request, payload.file_ids, self.user_id)
        taking = LeaveTaking(self.session, assessor.accounts, self.now)
        await taking.take(request, assessment.employment, assessment.counted)
        await emit(
            self.session,
            LEAVE_ENTERED,
            LeaveChanged(leave_request_id=request.id, by_user_id=self.user_id),
            aggregate_id=request.id,
            organization_id=self.organization_id,
        )
        request_id = request.id
        await self.session.commit()
        records = RecordRepository(self.session, LeaveRequest, self.organization_id)
        return found(await records.get(request_id))
