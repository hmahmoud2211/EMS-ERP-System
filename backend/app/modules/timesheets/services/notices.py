"""Whom timesheets tell (D-091, D-109), besides what the approval engine does: the employee, when
their approved sheet is opened again. Why is in the app, not in the message."""

from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import employee_account
from app.modules.timesheets.enums import TimesheetStatus
from app.modules.timesheets.events import TIMESHEET_REOPENED, TimesheetReopened
from app.modules.timesheets.models import TIMESHEET
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.shared.services.notification_types import NotificationMessage, NotificationType
from app.shared.services.outbox import Event


async def _tell_employee(
    session: AsyncSession, event: Event[TimesheetReopened]
) -> NotificationMessage | None:
    """Unless they have sent it once more already."""
    if event.organization_id is None:
        return None
    sheets = TimesheetRepository(session, event.organization_id)
    sheet = await sheets.get(event.payload.timesheet_id)
    if sheet is None or sheet.status != TimesheetStatus.DRAFT or sheet.number is None:
        return None
    account = await employee_account(session, event.organization_id, sheet.employee_id)
    if account is None:
        return None
    return NotificationMessage(
        recipient_user_ids=frozenset({account}),
        entity_type=TIMESHEET,
        entity_id=sheet.id,
        params={"number": sheet.number, "week": sheet.week_starts_on.isoformat()},
    )


NOTIFICATION_TYPES: Final[tuple[NotificationType[Any], ...]] = (
    NotificationType(
        "timesheets.reopened", TIMESHEET_REOPENED, _tell_employee, link="/timesheets/{id}"
    ),
)
