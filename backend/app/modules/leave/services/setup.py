"""What the module's services share (D-107): the order changes run in, and which leave years
count today."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Final
from zoneinfo import ZoneInfo

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.leave.models import LeaveSettings
from app.modules.leave.models.settings import DEFAULT_YEAR_START_MONTH
from app.modules.leave.years import LeaveYear, year_of
from app.modules.organizations.interface import Organization
from app.shared.repositories.records import RecordRepository
from app.shared.services.locks import lock_for_transaction

SETUP_LOCK: Final = "leave.setup"
EMPLOYEE_LOCK: Final = "leave.employee"


async def lock_setup(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """Changes to types, policies, and the leave year run one at a time in an organization. Taken
    before any row is locked."""
    await lock_for_transaction(session, SETUP_LOCK, organization_id)


async def lock_employees(session: AsyncSession, employee_ids: Collection[uuid.UUID]) -> None:
    """Whatever adds to somebody's ledger, or takes days of theirs, runs one at a time. Taken in
    one order, two jobs can't wait for each other."""
    for employee_id in sorted(employee_ids):
        await lock_for_transaction(session, EMPLOYEE_LOCK, employee_id)


def present() -> datetime:
    """The time where no request brings it: an approval's outcome, or an event."""
    return datetime.now(UTC)


@dataclass(frozen=True, slots=True)
class LeaveClock:
    """Today, and the leave years around it."""

    today: date
    start_month: int
    # The first whose accruals and expiries still follow the rules. Those before it are completed:
    # they stay as they are.
    first_year: LeaveYear

    @property
    def year(self) -> LeaveYear:
        return year_of(self.today, self.start_month)

    @property
    def last_day(self) -> date:
        """The last one that leave can be asked for. Nobody plans further, and the balance is
        worked out until then."""
        return self.year.next.end


async def settings_row(session: AsyncSession, organization_id: uuid.UUID) -> LeaveSettings | None:
    """None until the organization chooses anything."""
    return await RecordRepository(session, LeaveSettings, organization_id).one()


async def clock_of(session: AsyncSession, organization_id: uuid.UUID, now: datetime) -> LeaveClock:
    """By the organization's own day. The last leave year stays open until the job completes it."""
    organization = await session.get_one(Organization, organization_id)
    today = now.astimezone(ZoneInfo(organization.timezone)).date()
    settings = await settings_row(session, organization_id)
    month = settings.year_start_month if settings is not None else DEFAULT_YEAR_START_MONTH
    closed_through = settings.closed_through if settings is not None else None
    year = year_of(today, month)
    is_closed = closed_through is not None and closed_through >= year.previous.end
    return LeaveClock(today, month, year if is_closed else year.previous)
