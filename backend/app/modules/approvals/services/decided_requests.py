"""What an approval's outcome does to an employee's request (D-104, D-107), before its module's own
hook goes on."""

import uuid
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime
from enum import StrEnum
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import InstanceStatus
from app.modules.approvals.services.employee_requests import EmployeeRequest
from app.shared.repositories.records import RecordRepository
from app.shared.services.approvables import ApprovalOutcome, Outcome

_STATUSES: Final[Mapping[Outcome, StrEnum]] = {
    Outcome.APPROVED: InstanceStatus.APPROVED,
    Outcome.REJECTED: InstanceStatus.REJECTED,
    Outcome.RETURNED: InstanceStatus.RETURNED,
    Outcome.CANCELLED: InstanceStatus.CANCELLED,
}

_DECIDED: Final = (Outcome.APPROVED, Outcome.REJECTED, Outcome.CANCELLED)

# An `EmployeeRequestService.lock`.
type EmployeeLock = Callable[[AsyncSession, uuid.UUID], Awaitable[None]]


async def decided_request[ModelT: EmployeeRequest](
    session: AsyncSession,
    outcome: ApprovalOutcome,
    model: type[ModelT],
    lock: EmployeeLock,
    now: datetime,
    *,
    statuses: Mapping[Outcome, StrEnum] = _STATUSES,
) -> ModelT | None:
    """The request with its new status, under the employee's lock. None for a submission, which
    changed it already. `statuses` is for a kind that has others than the engine's."""
    status = statuses.get(outcome.outcome)
    if status is None:
        return None
    requests = RecordRepository(session, model, outcome.organization_id)
    request = await requests.get(outcome.entity_id)
    if request is None:
        msg = "An approval outlived its request"
        raise LookupError(msg)
    await lock(session, request.employee_id)
    request.status = status
    request.decided_at = now if outcome.outcome in _DECIDED else None
    await session.flush()  # The module's own queries read the table, not the session.
    return request
