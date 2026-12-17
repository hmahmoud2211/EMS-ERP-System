"""Somebody's balances as `account` works them out, from the ledger and the rules (D-107). A fixed
number of queries, however many employees and types."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import Employment
from app.modules.leave.account import NOTHING, Account, ByDay
from app.modules.leave.accrual import Service
from app.modules.leave.counting import taken_by_day
from app.modules.leave.enums import LeaveEntryKind
from app.modules.leave.models import LeaveType
from app.modules.leave.repositories.ledger import Holding, LedgerRepository
from app.modules.leave.repositories.requests import LeaveRequestRepository
from app.modules.leave.repositories.rules import PolicyRepository
from app.modules.leave.rules import Rule, RuleBook, rule_book
from app.modules.leave.services.setup import LeaveClock
from app.shared.repositories.records import RecordRepository


@dataclass(frozen=True, slots=True)
class Held:
    """A balance, and what the rules have entered for it so far."""

    account: Account
    accrued: ByDay
    expired: ByDay


def balances_of(leave_type: LeaveType) -> list[uuid.UUID]:
    """The types whose balance a leave of this one is taken off."""
    own = [leave_type.id] if leave_type.has_balance else []
    also = leave_type.also_deducts_from_id
    return own if also is None else [*own, also]


class Accounts:
    def __init__(
        self, session: AsyncSession, organization_id: uuid.UUID, clock: LeaveClock
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.clock = clock
        self.ledger = LedgerRepository(session, organization_id)
        self.requests = LeaveRequestRepository(session, organization_id)
        self._types: dict[uuid.UUID, LeaveType] | None = None
        self._rules: dict[uuid.UUID, list[Rule]] | None = None

    async def types(self) -> dict[uuid.UUID, LeaveType]:
        """All of the organization's, whatever their status."""
        if self._types is None:
            records = RecordRepository(self.session, LeaveType, self.organization_id)
            self._types = {each.id: each for each in await records.all(order_by=[LeaveType.code])}
        return self._types

    async def book(self, type_id: uuid.UUID, branch_id: uuid.UUID) -> RuleBook:
        if self._rules is None:
            self._rules = await PolicyRepository(self.session, self.organization_id).rules()
        return rule_book(self._rules.get(type_id, ()), branch_id)

    async def held(
        self,
        employed: Mapping[uuid.UUID, Employment],
        type_ids: Collection[uuid.UUID] | None = None,
    ) -> dict[Holding, Held]:
        """Of each employee, for these types, or for all that have a balance."""
        start = self.clock.first_year.start
        opening = await self.ledger.before(employed, start)
        moved: dict[tuple[Holding, LeaveEntryKind], dict[date, Decimal]] = defaultdict(dict)
        for movement in await self.ledger.since(employed, start):
            moved[movement.holding, movement.kind][movement.on] = movement.days
        types = await self.types()
        wanted = [
            type_id
            for type_id, each in types.items()
            if each.has_balance and (type_ids is None or type_id in type_ids)
        ]
        held = {}
        for employee_id, employment in employed.items():
            service = Service(employment.joined_on, employment.left_on)
            for type_id in wanted:
                holding = (employee_id, type_id)
                account = Account(
                    await self.book(type_id, employment.branch_id),
                    service,
                    self.clock.first_year,
                    opening.get(holding, NOTHING),
                    moved[holding, LeaveEntryKind.USAGE],
                    moved[holding, LeaveEntryKind.ADJUSTMENT],
                )
                accrued = moved[holding, LeaveEntryKind.ACCRUAL]
                held[holding] = Held(account, accrued, moved[holding, LeaveEntryKind.EXPIRY])
        return held

    async def undecided(
        self, employee_ids: Collection[uuid.UUID], *, but: uuid.UUID | None = None
    ) -> dict[Holding, dict[date, Decimal]]:
        """What leave that waits to be decided would take, by day. `but` leaves one out."""
        types = await self.types()
        by_employee = await self.requests.undecided(employee_ids)
        requests = [each for some in by_employee.values() for each in some if each.id != but]
        days = await self.requests.days_of([each.id for each in requests])
        taken: dict[Holding, dict[date, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
        for request in requests:
            counted = [(day.leave_date, day.days) for day in days[request.id]]
            of_one = taken_by_day(request.starts_on, counted, self.clock.start_month)
            for type_id in balances_of(types[request.leave_type_id]):
                for on, worth in of_one.items():
                    taken[request.employee_id, type_id][on] += worth
        return taken
