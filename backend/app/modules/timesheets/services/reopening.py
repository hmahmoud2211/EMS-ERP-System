"""Opening an approved sheet of somebody else's again (D-109), under `timesheets.reopen`.

It is their draft once more, to correct and send for a new approval. The one it had stays as it
was decided.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.employees.interface import own_employee_id
from app.modules.timesheets.enums import TimesheetStatus
from app.modules.timesheets.events import TIMESHEET_REOPENED, TimesheetReopened
from app.modules.timesheets.exceptions import TimesheetError, timesheet_error
from app.modules.timesheets.models import Timesheet
from app.modules.timesheets.repositories.timesheets import TimesheetRepository
from app.modules.timesheets.schemas.sheets import TimesheetReopen
from app.modules.timesheets.services.setup import lock_employee
from app.shared.services.outbox import emit
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


async def reopen(
    session: AsyncSession, access: AccessContext, timesheet_id: uuid.UUID, payload: TimesheetReopen
) -> Timesheet:
    """`403` for one's own, and `409` for one that isn't approved."""
    sheets = TimesheetRepository(session, access.organization_id)
    sheet = found(await sheets.sent_by(access.scope, timesheet_id))
    if sheet.employee_id == await own_employee_id(session, access):
        raise timesheet_error(TimesheetError.OWN_SHEET)
    await lock_employee(session, sheet.employee_id)
    sheet = found(await sheets.get(timesheet_id, lock=True))
    ensure_version(sheet.version, payload.version)
    if sheet.status != TimesheetStatus.APPROVED:
        raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
    sheet.status = TimesheetStatus.DRAFT
    sheet.decided_at = None
    sheet.reopen_reason = payload.reason
    await emit(
        session,
        TIMESHEET_REOPENED,
        TimesheetReopened(timesheet_id=sheet.id),
        aggregate_id=sheet.id,
        organization_id=sheet.organization_id,
    )
    await session.commit()
    return found(await sheets.get(timesheet_id))
