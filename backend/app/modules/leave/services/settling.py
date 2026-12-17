"""Entering in the ledger what the rules give and let expire (D-107).

The ledger is compared with what it should have by today, and gets the difference: so doing it
twice does nothing, a day that was missed is made up for, and a policy, a joining date, or a branch
that changed is followed, as far back as the leave year goes. Completed leave years stay as they
are. Nothing in the ledger is ever changed: a difference is an entry of its own.
"""

import uuid
from collections.abc import Mapping
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import Employment
from app.modules.leave.account import NOTHING, ByDay
from app.modules.leave.enums import LeaveEntryKind
from app.modules.leave.models import LeaveLedgerEntry
from app.modules.leave.services.accounts import Accounts


async def settle(
    session: AsyncSession, accounts: Accounts, employed: Mapping[uuid.UUID, Employment]
) -> int:
    """Under the employees' locks, and in the caller's transaction. How many entries it added."""
    today = accounts.clock.today
    entries = []
    await session.flush()
    for (employee_id, type_id), held in (await accounts.held(employed)).items():
        course = held.account.course(today)
        compared = (
            (LeaveEntryKind.ACCRUAL, course.accrued, held.accrued),
            (LeaveEntryKind.EXPIRY, course.expired, held.expired),
        )
        for kind, due, entered in compared:
            for on, days in _differences(due, entered, today).items():
                entries.append(
                    LeaveLedgerEntry(
                        organization_id=accounts.organization_id,
                        employee_id=employee_id,
                        leave_type_id=type_id,
                        kind=kind,
                        effective_on=on,
                        days=days,
                    )
                )
    session.add_all(entries)
    await session.flush()
    return len(entries)


def _differences(due: ByDay, entered: ByDay, today: date) -> ByDay:
    days = sorted(on for on in due.keys() | entered.keys() if on <= today)
    differences = {on: due.get(on, NOTHING) - entered.get(on, NOTHING) for on in days}
    return {on: days for on, days in differences.items() if days}
