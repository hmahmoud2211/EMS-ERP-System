"""Counting approved leave again after its employee's plan or a holiday changed (D-107): what
differs goes back to the ledger, or comes off it. Leave that has been over for a week stays as it
was counted."""

import uuid
from collections.abc import Sequence
from datetime import datetime, timedelta
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import InstanceStatus
from app.modules.leave.models import LeaveRequest
from app.modules.leave.repositories.requests import LeaveRequestRepository
from app.modules.leave.services.accounts import Accounts
from app.modules.leave.services.approvals import span_of
from app.modules.leave.services.assessing import LeaveAssessor
from app.modules.leave.services.setup import LeaveClock, lock_employees
from app.modules.leave.services.taking import LeaveTaking
from app.shared.services.jobs import JobContext

LOOK_BACK: Final = timedelta(days=7)


async def recount(
    context: JobContext, organization_id: uuid.UUID, clock: LeaveClock, now: datetime
) -> int:
    """How many leaves came to something else."""
    async with context.sessions() as session:
        requests = LeaveRequestRepository(session, organization_id)
        due = await requests.approved_until(clock.today - LOOK_BACK)
    changed = 0
    for employee_id, request_ids in due.items():
        async with context.sessions() as session:
            await lock_employees(session, [employee_id])
            changed += await _recount(session, organization_id, request_ids, clock, now)
            await session.commit()
    return changed


async def _recount(
    session: AsyncSession,
    organization_id: uuid.UUID,
    request_ids: Sequence[uuid.UUID],
    clock: LeaveClock,
    now: datetime,
) -> int:
    accounts = Accounts(session, organization_id, clock)
    assessor = LeaveAssessor(session, organization_id, accounts)
    taking = LeaveTaking(session, accounts, now)
    requests = await accounts.requests.all(
        LeaveRequest.id.in_(request_ids), LeaveRequest.status == InstanceStatus.APPROVED
    )
    days = await accounts.requests.days_of([request.id for request in requests])
    changed = 0
    for request in requests:
        employment = await assessor.employment(request.employee_id)
        leave_type = (await accounts.types())[request.leave_type_id]
        counted = await assessor.count(employment, leave_type, span_of(request))
        before = [(day.leave_date, day.part, day.days) for day in days[request.id]]
        # While nothing says which days they work, it stays as it was counted.
        if counted is None or before == [(day.leave_date, day.part, day.days) for day in counted]:
            continue
        await taking.take(request, employment, counted)
        changed += 1
    return changed
