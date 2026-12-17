"""What approved leave does (D-107): its days, what it takes off the ledger, and the days attendance
no longer expects somebody. Giving it back is the same, with nothing left of it.

Each writes only what differs from what is there, so leave counted again after a change of plan
gets one more entry, for the difference.
"""

import uuid
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.interface import TimeOffSource, excuse
from app.modules.employees.interface import Employment
from app.modules.leave.account import NOTHING
from app.modules.leave.counting import CountedDay, taken_by_day
from app.modules.leave.enums import LeaveEntryKind
from app.modules.leave.models import LEAVE_REQUEST, LeaveDay, LeaveLedgerEntry, LeaveRequest
from app.modules.leave.services.accounts import Accounts, balances_of
from app.modules.leave.services.settling import settle


async def set_days(
    session: AsyncSession, accounts: Accounts, request: LeaveRequest, counted: Sequence[CountedDay]
) -> None:
    """What the leave comes to, while it is asked for too."""
    request.days = sum((day.days for day in counted), NOTHING)
    await session.flush()
    current = {
        day.leave_date: day for day in (await accounts.requests.days_of([request.id]))[request.id]
    }
    for day in counted:
        row = current.pop(day.leave_date, None)
        if row is None:
            row = LeaveDay(
                organization_id=request.organization_id,
                leave_request_id=request.id,
                leave_date=day.leave_date,
            )
            session.add(row)
        row.part, row.days = day.part, day.days
    for gone in current.values():
        await session.delete(gone)
    await session.flush()


class LeaveTaking:
    """Under the employee's lock, and in the caller's transaction."""

    def __init__(self, session: AsyncSession, accounts: Accounts, now: datetime) -> None:
        self.session = session
        self.accounts = accounts
        self.now = now

    async def take(
        self, request: LeaveRequest, employment: Employment, counted: Sequence[CountedDay]
    ) -> None:
        await set_days(self.session, self.accounts, request, counted)
        leave_type = (await self.accounts.types())[request.leave_type_id]
        days = [(day.leave_date, day.days) for day in counted]
        taken = taken_by_day(request.starts_on, days, self.accounts.clock.start_month)
        due = {
            (type_id, on): worth
            for type_id in balances_of(leave_type)
            for on, worth in taken.items()
        }
        await self._enter(request, due)
        await self._excuse(request, {day.leave_date: day for day in counted if day.is_worked})
        await settle(self.session, self.accounts, {request.employee_id: employment})

    async def give_back(self, request: LeaveRequest, employment: Employment) -> None:
        """Its days stay, for the record."""
        await self._enter(request, {})
        await self._excuse(request, {})
        await settle(self.session, self.accounts, {request.employee_id: employment})

    async def _enter(
        self, request: LeaveRequest, due: Mapping[tuple[uuid.UUID, date], Decimal]
    ) -> None:
        entered = await self.accounts.ledger.taken_by(request.id)
        for type_id, on in sorted(due.keys() | entered.keys()):
            days = due.get((type_id, on), NOTHING) - entered.get((type_id, on), NOTHING)
            if days:
                entry = LeaveLedgerEntry(
                    organization_id=request.organization_id,
                    employee_id=request.employee_id,
                    leave_type_id=type_id,
                    kind=LeaveEntryKind.USAGE,
                    effective_on=on,
                    days=days,
                    leave_request_id=request.id,
                )
                self.session.add(entry)
        await self.session.flush()

    async def _excuse(self, request: LeaveRequest, days: Mapping[date, CountedDay]) -> None:
        source = TimeOffSource(
            request.organization_id, request.employee_id, LEAVE_REQUEST, request.id
        )
        parts = {on: day.part for on, day in days.items()}
        await excuse(self.session, source, parts, self.now)
