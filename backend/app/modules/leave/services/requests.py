"""Leave that employees ask for (D-107). Once approved, it is taken off their balance."""

import uuid
from collections.abc import Sequence
from typing import ClassVar

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.modules.approvals.interface import OPEN_STATUSES, EmployeeRequestService, InstanceStatus
from app.modules.employees.interface import own_employee_id
from app.modules.leave.enums import LeaveOrigin
from app.modules.leave.exceptions import LeaveError, leave_error
from app.modules.leave.models import HOLDING_STATUSES, LEAVE_REQUEST, LeaveRequest
from app.modules.leave.permissions import REQUESTS_MANAGE, VIEW
from app.modules.leave.schemas.requests import (
    LeaveDocumentsAdd,
    LeavePreviewRequest,
    LeaveRequestCancel,
    LeaveRequestCreate,
    LeaveRequestResubmit,
)
from app.modules.leave.services.approvals import facts_of
from app.modules.leave.services.assessing import Assessment, LeaveAssessor, LeaveCase
from app.modules.leave.services.cancellation import LeaveCancellation
from app.modules.leave.services.cases import case_of
from app.modules.leave.services.documents import set_documents
from app.modules.leave.services.numbers import LEAVE_NUMBERS
from app.modules.leave.services.setup import lock_employees
from app.modules.leave.services.taking import set_days
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class LeaveRequestService(EmployeeRequestService[LeaveRequest]):
    model = LeaveRequest
    entity_type = LEAVE_REQUEST
    numbers = LEAVE_NUMBERS
    view_permission = VIEW
    unavailable: ClassVar[AppError] = leave_error(LeaveError.APPROVAL_UNAVAILABLE)

    @staticmethod
    async def lock(session: AsyncSession, employee_id: uuid.UUID) -> None:
        await lock_employees(session, [employee_id])

    async def preview(self, payload: LeavePreviewRequest) -> Assessment:
        """What it would come to, for the signed-in person. Nothing is kept."""
        employee_id = found(await own_employee_id(self.session, self.member))
        assessor = await self._assessor()
        case = await case_of(
            assessor,
            employee_id,
            payload,
            has_document=payload.has_document,
            request_id=payload.leave_request_id,
        )
        return await assessor.assess(case, asks=True)

    async def create(self, payload: LeaveRequestCreate) -> LeaveRequest:
        employee_id = await self._employee()
        assessor = await self._assessor()
        case = await case_of(assessor, employee_id, payload, has_document=bool(payload.file_ids))
        assessment = await assessor.assess(case, asks=True)
        assessment.ensure()
        kind = await self._chosen(payload.request_type_id)
        request = new_request(self.organization_id, case, LeaveOrigin.REQUEST, payload.reason)
        request.number = await self._number()
        await self._write(assessor, request, assessment, payload.file_ids)
        facts = facts_of(request, case.leave_type, assessor.clock.today)
        return await self._submit(request, kind, facts)

    async def resubmit(self, request_id: uuid.UUID, payload: LeaveRequestResubmit) -> LeaveRequest:
        """A returned one, with what it asks for now."""
        request = await self._to_change(request_id, payload.version)
        if request.status != InstanceStatus.RETURNED:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        assessor = await self._assessor()
        case = await case_of(
            assessor,
            request.employee_id,
            payload,
            has_document=bool(payload.file_ids),
            request_id=request.id,
        )
        assessment = await assessor.assess(case, asks=True)
        assessment.ensure()
        set_case(request, case, payload.reason)
        await self._write(assessor, request, assessment, payload.file_ids)
        facts = facts_of(request, case.leave_type, assessor.clock.today)
        return await self._resubmit(request, facts)

    async def cancel(self, request_id: uuid.UUID, payload: LeaveRequestCancel) -> LeaveRequest:
        """Before it is decided, as its workflow allows. Once approved, see `cancellation`."""
        request = await self.get(request_id)
        if request.status in OPEN_STATUSES:
            request = await self._to_change(request_id, payload.version)
            return await self._cancel(request, payload.reason)
        is_own = request.employee_id == await own_employee_id(self.session, self.member)
        if not is_own and not await self._reaches(REQUESTS_MANAGE, request):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        request = await self._locked(request, payload.version)
        cancellation = LeaveCancellation(self.session, await self._assessor(), self.now)
        await cancellation.cancel(request, payload.reason, is_own=is_own, user_id=self.user_id)
        return await self._committed(request)

    async def add_documents(
        self, request_id: uuid.UUID, payload: LeaveDocumentsAdd
    ) -> LeaveRequest:
        """To one's own, or by HR: what it already has stays, for whoever decided by it."""
        request = await self.get(request_id)
        if request.employee_id != await own_employee_id(
            self.session, self.member
        ) and not await self._reaches(REQUESTS_MANAGE, request):
            raise AppError(ErrorCode.PERMISSION_DENIED)
        request = await self._locked(request, payload.version)
        if request.status not in HOLDING_STATUSES:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        file_ids = list(dict.fromkeys([*request.file_ids, *payload.file_ids]))
        await set_documents(self.session, request, file_ids, self.user_id)
        return await self._committed(request)

    async def _assessor(self) -> LeaveAssessor:
        return await LeaveAssessor.at(self.session, self.organization_id, self.now)

    async def _locked(self, request: LeaveRequest, version: int) -> LeaveRequest:
        await self.lock(self.session, request.employee_id)
        request = found(await self.records.get(request.id, lock=True))
        ensure_version(request.version, version)
        return request

    async def _write(
        self,
        assessor: LeaveAssessor,
        request: LeaveRequest,
        assessment: Assessment,
        file_ids: Sequence[uuid.UUID],
    ) -> None:
        request.days = assessment.days
        self.session.add(request)
        await set_documents(self.session, request, file_ids, self.user_id)
        await set_days(self.session, assessor.accounts, request, assessment.counted)


def new_request(
    organization_id: uuid.UUID, case: LeaveCase, origin: LeaveOrigin, reason: str | None
) -> LeaveRequest:
    request = LeaveRequest(
        id=uuid.uuid7(),
        organization_id=organization_id,
        employee_id=case.employee_id,
        origin=origin,
        status=InstanceStatus.IN_REVIEW,
        file_ids=[],
    )
    set_case(request, case, reason)
    return request


def set_case(request: LeaveRequest, case: LeaveCase, reason: str | None) -> None:
    request.leave_type_id = case.leave_type.id
    request.starts_on, request.ends_on = case.span.starts_on, case.span.ends_on
    request.starts_midday = case.span.starts_midday
    request.ends_midday = case.span.ends_midday
    request.reason = reason
