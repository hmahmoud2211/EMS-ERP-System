"""Read models of leave and of the ledger (D-107), with a fixed number of queries per page."""

import uuid
from collections.abc import Collection, Mapping, Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import translate
from app.core.permissions import Caller
from app.core.request_context import locale_var
from app.modules.approvals.interface import RecordApproval, current_approval
from app.modules.employees.interface import EmployeeSummary, employees_in
from app.modules.leave.models import (
    LEAVE_REQUEST,
    LeaveLedgerEntry,
    LeavePolicy,
    LeaveRequest,
    LeaveType,
)
from app.modules.leave.repositories.requests import LeaveRequestRepository
from app.modules.leave.repositories.rules import PolicyRepository
from app.modules.leave.schemas.balances import LeaveLedgerEntryRead
from app.modules.leave.schemas.policies import LeavePolicyRead
from app.modules.leave.schemas.requests import (
    LeaveCalendarEntry,
    LeaveConfidential,
    LeaveDayRead,
    LeaveEffect,
    LeavePreview,
    LeaveRefusal,
    LeaveRequestListItem,
    LeaveRequestRead,
)
from app.modules.leave.services.assessing import Assessment
from app.modules.leave.services.documents import may_see_confidential
from app.modules.organizations.interface import Branch, find_all
from app.shared.repositories.records import RecordRepository
from app.shared.schemas.files import FileRead
from app.shared.services.files.attachments import files_of
from app.shared.services.files.papers import file_owner
from app.shared.services.scope import DataScope, OrgScope


class LeaveViews:
    """Of records the caller may already see."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id
        self.requests = LeaveRequestRepository(session, organization_id)

    async def items(self, requests: Sequence[LeaveRequest]) -> list[LeaveRequestListItem]:
        people = await self._people(each.employee_id for each in requests)
        types = await self._types(each.leave_type_id for each in requests)
        return [
            LeaveRequestListItem.model_validate(
                _columns(each)
                | {"employee": people[each.employee_id], "leave_type": types[each.leave_type_id]}
            )
            for each in requests
        ]

    async def request(self, request: LeaveRequest, member: Caller) -> LeaveRequestRead:
        [item] = await self.items([request])
        days = (await self.requests.days_of([request.id]))[request.id]
        state = await current_approval(
            self.session, self.organization_id, LEAVE_REQUEST, request.id
        )
        return LeaveRequestRead(
            **item.model_dump(),
            counted_days=[LeaveDayRead.model_validate(day) for day in days],
            confidential=await self._confidential(request, member),
            approval=RecordApproval.model_validate(state) if state is not None else None,
        )

    async def away(self, requests: Sequence[LeaveRequest]) -> list[LeaveCalendarEntry]:
        people = await self._people(each.employee_id for each in requests)
        return [
            LeaveCalendarEntry.model_validate(
                _columns(each) | {"employee": people[each.employee_id]}
            )
            for each in requests
        ]

    async def entries(self, entries: Sequence[LeaveLedgerEntry]) -> list[LeaveLedgerEntryRead]:
        people = await self._people(each.employee_id for each in entries)
        types = await self._types(each.leave_type_id for each in entries)
        requests = await self.requests.among(
            {each.leave_request_id for each in entries if each.leave_request_id is not None}
        )
        return [
            LeaveLedgerEntryRead.model_validate(
                _columns(each)
                | {
                    "employee": people[each.employee_id],
                    "leave_type": types[each.leave_type_id],
                    "leave_request": requests.get(each.leave_request_id)
                    if each.leave_request_id is not None
                    else None,
                }
            )
            for each in entries
        ]

    async def policies(self, policies: Sequence[LeavePolicy]) -> list[LeavePolicyRead]:
        types = await self._types(each.leave_type_id for each in policies)
        branch_ids = [each.branch_id for each in policies if each.branch_id is not None]
        branches = await find_all(self.session, self.organization_id, Branch, branch_ids)
        repository = PolicyRepository(self.session, self.organization_id)
        steps = await repository.steps([each.id for each in policies])
        return [
            LeavePolicyRead.model_validate(
                _columns(each)
                | {
                    "leave_type": types[each.leave_type_id],
                    "branch": branches[each.branch_id] if each.branch_id is not None else None,
                    "steps": steps[each.id],
                }
            )
            for each in policies
        ]

    async def _confidential(
        self, request: LeaveRequest, member: Caller
    ) -> LeaveConfidential | None:
        if not await may_see_confidential(self.session, member, request):
            return None
        files = await files_of(self.session, file_owner(request))
        return LeaveConfidential(
            reason=request.reason,
            cancel_reason=request.cancel_reason,
            files=[FileRead.model_validate(file) for file in files],
        )

    async def _people(self, employee_ids: Any) -> Mapping[uuid.UUID, EmployeeSummary]:
        scope = OrgScope(self.organization_id, DataScope.ORGANIZATION)
        employed = await employees_in(self.session, scope, set(employee_ids))
        return {employee_id: each.summary for employee_id, each in employed.items()}

    async def _types(self, type_ids: Any) -> Mapping[uuid.UUID, LeaveType]:
        wanted: Collection[uuid.UUID] = set(type_ids)
        return await RecordRepository(self.session, LeaveType, self.organization_id).among(wanted)


def preview_of(assessment: Assessment) -> LeavePreview:
    """What a leave would come to, and the error that sending it would give, if any."""
    refusal = assessment.refusal
    return LeavePreview(
        days=assessment.days,
        counted_days=[LeaveDayRead.model_validate(day) for day in assessment.counted],
        effects=[
            LeaveEffect.model_validate(
                {
                    "leave_type": effect.leave_type,
                    "effective_on": effect.on,
                    "before": effect.before,
                    "days": effect.days,
                    "after": effect.after,
                }
            )
            for effect in assessment.effects
        ],
        refusal=LeaveRefusal(
            code=refusal.code,
            message=translate(f"errors.{refusal.code}", locale_var.get()),
            field=refusal.where,
            params={name: str(value) for name, value in refusal.params.items()},
        )
        if refusal is not None
        else None,
    )


def _columns(record: LeaveRequest | LeaveLedgerEntry | LeavePolicy) -> dict[str, Any]:
    return {column.key: getattr(record, column.key) for column in record.__table__.columns}
