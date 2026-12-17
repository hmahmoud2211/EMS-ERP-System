"""Leave that was approved and won't be taken after all (D-107): the ledger gets it back, and
attendance expects the employee again."""

import uuid
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.approvals.interface import InstanceStatus
from app.modules.leave.events import LEAVE_CANCELLED, LeaveChanged
from app.modules.leave.exceptions import LeaveError, leave_error
from app.modules.leave.models import LeaveRequest
from app.modules.leave.services.assessing import LeaveAssessor
from app.modules.leave.services.taking import LeaveTaking
from app.shared.services.outbox import emit


class LeaveCancellation:
    """Under the employee's lock, and in the caller's transaction."""

    def __init__(self, session: AsyncSession, assessor: LeaveAssessor, now: datetime) -> None:
        self.session = session
        self.assessor = assessor
        self.now = now

    async def cancel(
        self, request: LeaveRequest, reason: str | None, *, is_own: bool, user_id: uuid.UUID
    ) -> None:
        """One's own until it begins. From then on it is HR's, who say why, and only as far back as
        the last leave year."""
        if request.status != InstanceStatus.APPROVED:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        clock = self.assessor.clock
        if is_own and request.starts_on <= clock.today:
            raise leave_error(LeaveError.ALREADY_BEGUN)
        if not is_own and reason is None:
            detail = field_detail("reason", FieldErrorCode.REQUIRED)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        if request.starts_on < clock.year.previous.start:
            raise leave_error(LeaveError.TOO_LATE)
        request.status = InstanceStatus.CANCELLED
        request.cancelled_at = self.now
        request.cancel_reason = reason
        await self.session.flush()
        employment = await self.assessor.employment(request.employee_id)
        taking = LeaveTaking(self.session, self.assessor.accounts, self.now)
        await taking.give_back(request, employment)
        await emit(
            self.session,
            LEAVE_CANCELLED,
            LeaveChanged(leave_request_id=request.id, by_user_id=user_id),
            aggregate_id=request.id,
            organization_id=request.organization_id,
        )
