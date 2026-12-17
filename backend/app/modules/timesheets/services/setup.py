"""What the module's services share (D-109): the order changes run in, and which day begins a
week."""

import uuid
from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.timesheets.models import TimesheetSettings
from app.modules.timesheets.models.settings import DEFAULT_WEEK_START
from app.shared.repositories.records import RecordRepository
from app.shared.services.locks import lock_for_transaction

SETUP_LOCK: Final = "timesheets.setup"
EMPLOYEE_LOCK: Final = "timesheets.employee"


async def lock_setup(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """The first sheet of a week, and a change of the day that begins one, wait for each other."""
    await lock_for_transaction(session, SETUP_LOCK, organization_id)


async def lock_employee(session: AsyncSession, employee_id: uuid.UUID) -> None:
    """Whatever changes somebody's sheets runs one at a time."""
    await lock_for_transaction(session, EMPLOYEE_LOCK, employee_id)


def present() -> datetime:
    """The time where no request brings it: an approval's outcome."""
    return datetime.now(UTC)


async def settings_row(
    session: AsyncSession, organization_id: uuid.UUID
) -> TimesheetSettings | None:
    """None until the organization chooses anything."""
    return await RecordRepository(session, TimesheetSettings, organization_id).one()


async def week_start_of(session: AsyncSession, organization_id: uuid.UUID) -> int:
    row = await settings_row(session, organization_id)
    return row.week_start if row is not None else DEFAULT_WEEK_START
