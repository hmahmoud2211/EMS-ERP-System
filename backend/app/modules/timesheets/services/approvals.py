"""What the approval engine knows of timesheets, and what its outcomes do to them (D-089,
D-109)."""

from collections.abc import Mapping
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import decided_request
from app.modules.timesheets.enums import TimesheetStatus
from app.modules.timesheets.models import TIMESHEET, Timesheet
from app.modules.timesheets.services import setup
from app.shared.services.approvables import ApprovableType, ApprovalOutcome, Fact, FactKind, Outcome

_STATUSES: Final[Mapping[Outcome, TimesheetStatus]] = {
    Outcome.APPROVED: TimesheetStatus.APPROVED,
    Outcome.REJECTED: TimesheetStatus.REJECTED,
    Outcome.RETURNED: TimesheetStatus.RETURNED,
    # Withdrawn: the week still needs its sheet.
    Outcome.CANCELLED: TimesheetStatus.DRAFT,
}


async def apply_timesheet(session: AsyncSession, outcome: ApprovalOutcome) -> None:
    await decided_request(
        session,
        outcome,
        Timesheet,
        setup.lock_employee,
        setup.present(),
        statuses=_STATUSES,
    )


APPROVABLES: Final = (
    ApprovableType(
        TIMESHEET,
        hook=apply_timesheet,
        facts=(Fact("minutes", FactKind.DECIMAL), Fact("days_late", FactKind.DECIMAL)),
        link="/timesheets/{id}",
    ),
)
