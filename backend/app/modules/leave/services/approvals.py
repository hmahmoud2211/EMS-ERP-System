"""What the approval engine knows of leave, and what its outcomes do to it (D-089, D-107)."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import InstanceStatus, decided_request
from app.modules.leave.counting import LeaveSpan
from app.modules.leave.models import LEAVE_REQUEST, LeaveRequest, LeaveType
from app.modules.leave.services import setup
from app.modules.leave.services.assessing import LeaveAssessor, LeaveCase
from app.modules.leave.services.taking import LeaveTaking
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalOutcome,
    Fact,
    FactKind,
    FactValue,
)


async def lock_employee(session: AsyncSession, employee_id: uuid.UUID) -> None:
    await setup.lock_employees(session, [employee_id])


async def apply_leave(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    """Its days are counted again as it is approved. `409` for the approver when it doesn't fit any
    more, such as for want of balance: it is returned or rejected instead."""
    now = setup.present()
    request = await decided_request(session, outcome, LeaveRequest, lock_employee, now)
    if request is None or request.status != InstanceStatus.APPROVED:
        return
    assessor = await LeaveAssessor.at(session, outcome.organization_id, now)
    leave_type = (await assessor.accounts.types())[request.leave_type_id]
    case = LeaveCase(request.employee_id, leave_type, span_of(request), request_id=request.id)
    assessment = await assessor.assess(case, asks=False)
    assessment.ensure()
    taking = LeaveTaking(session, assessor.accounts, now)
    await taking.take(request, assessment.employment, assessment.counted)


def span_of(request: LeaveRequest) -> LeaveSpan:
    return LeaveSpan(request.starts_on, request.ends_on, request.starts_midday, request.ends_midday)


def facts_of(request: LeaveRequest, leave_type: LeaveType, today: date) -> dict[str, FactValue]:
    """What a workflow's conditions may ask about."""
    return {
        "days": request.days,
        "leave_type_id": leave_type.id,
        "is_paid": leave_type.is_paid,
        "notice_days": Decimal((request.starts_on - today).days),
    }


APPROVABLES: Final = (
    ApprovableType(
        LEAVE_REQUEST,
        hook=apply_leave,
        facts=(
            Fact("days", FactKind.DECIMAL),
            Fact("leave_type_id", FactKind.UUID),
            Fact("is_paid", FactKind.BOOLEAN),
            Fact("notice_days", FactKind.DECIMAL),
        ),
        link="/leave/requests/{id}",
    ),
)
