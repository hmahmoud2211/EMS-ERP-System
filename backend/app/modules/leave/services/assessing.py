"""Whether a leave can be, how many days it comes to, and what that leaves (D-107).

The same answer serves the preview, a request as it is sent, HR's entries, and the moment of
approval, when the plan or the balance may have changed since.
"""

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.interface import planned_days
from app.modules.employees.interface import Employment, employees_in
from app.modules.leave.account import NOTHING
from app.modules.leave.conditions import Refusal, refused_by_dates, refused_by_days
from app.modules.leave.counting import CountedDay, LeaveSpan, counted_days, taken_by_day
from app.modules.leave.enums import DayCount
from app.modules.leave.exceptions import LeaveError
from app.modules.leave.models import LeaveType
from app.modules.leave.services.accounts import Accounts, balances_of
from app.modules.leave.services.setup import clock_of
from app.shared.schemas.period import Period
from app.shared.services.records import found
from app.shared.services.scope import DataScope, OrgScope


@dataclass(frozen=True, slots=True)
class LeaveCase:
    """A leave as it is asked for."""

    employee_id: uuid.UUID
    leave_type: LeaveType
    span: LeaveSpan
    has_document: bool = False
    # The request itself, whose own days don't stand in its way.
    request_id: uuid.UUID | None = None


@dataclass(frozen=True, slots=True)
class Effect:
    """What a leave does to a balance, on its first day in a leave year."""

    leave_type: LeaveType
    on: date
    # With everything that is approved or still to be decided.
    before: Decimal
    days: Decimal

    @property
    def after(self) -> Decimal:
        return self.before - self.days


@dataclass(frozen=True, slots=True)
class Assessment:
    employment: Employment
    counted: list[CountedDay] = field(default_factory=list)
    effects: list[Effect] = field(default_factory=list)
    refusal: Refusal | None = None

    @property
    def days(self) -> Decimal:
        return sum((day.days for day in self.counted), NOTHING)

    def ensure(self) -> None:
        if self.refusal is not None:
            raise self.refusal.error()


class LeaveAssessor:
    """Of one moment, and for one organization."""

    def __init__(
        self, session: AsyncSession, organization_id: uuid.UUID, accounts: Accounts
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.accounts = accounts
        self.clock = accounts.clock

    @classmethod
    async def at(
        cls, session: AsyncSession, organization_id: uuid.UUID, now: datetime
    ) -> LeaveAssessor:
        clock = await clock_of(session, organization_id, now)
        return cls(session, organization_id, Accounts(session, organization_id, clock))

    async def assess(self, case: LeaveCase, *, asks: bool) -> Assessment:
        """`asks`: somebody asks for it, so the policy's own conditions count as well."""
        employment = await self.employment(case.employee_id)
        book = await self.accounts.book(case.leave_type.id, employment.branch_id)
        rule = book.on(case.span.starts_on)
        counted = await self.count(employment, case.leave_type, case.span)
        days = sum((day.days for day in counted or ()), NOTHING)
        effects, is_short = await self._effects(employment, case, counted or [])
        by_dates = by_days = None
        if asks:
            by_dates = refused_by_dates(case.span, rule, employment.joined_on, self.clock.today)
            if rule is not None:
                by_days = refused_by_days(days, rule, has_document=case.has_document)
        refusals = (
            _not_employed(employment, case.span, asks=asks),
            by_dates,
            Refusal(LeaveError.NO_WORK_CALENDAR) if counted is None else None,
            Refusal(LeaveError.NO_DAYS) if not days else None,
            by_days,
            Refusal(LeaveError.OVERLAP) if await self._overlaps(case) else None,
            Refusal(LeaveError.INSUFFICIENT_BALANCE) if is_short else None,
        )
        refusal = next((each for each in refusals if each is not None), None)
        return Assessment(employment, counted or [], effects, refusal)

    async def employment(self, employee_id: uuid.UUID) -> Employment:
        scope = OrgScope(self.organization_id, DataScope.ORGANIZATION)
        return found((await employees_in(self.session, scope, [employee_id])).get(employee_id))

    async def count(
        self, employment: Employment, leave_type: LeaveType, span: LeaveSpan
    ) -> list[CountedDay] | None:
        """None while nothing says which days they work."""
        employee_id = employment.summary.id
        period = Period(span.starts_on, span.ends_on)
        planned = await planned_days(
            self.session, self.organization_id, {employee_id: employment}, period
        )
        return counted_days(span, planned.get(employee_id, []), DayCount(leave_type.day_count))

    async def _overlaps(self, case: LeaveCase) -> bool:
        period = Period(case.span.starts_on, case.span.ends_on)
        others = await self.accounts.requests.holding(case.employee_id, period)
        return any(
            case.span.overlaps(
                LeaveSpan(each.starts_on, each.ends_on, each.starts_midday, each.ends_midday)
            )
            for each in others
            if each.id != case.request_id
        )

    async def _effects(
        self, employment: Employment, case: LeaveCase, counted: list[CountedDay]
    ) -> tuple[list[Effect], bool]:
        """On each balance, and whether one of them would fall short: on its first day, or at any
        other leave from then on."""
        types = await self.accounts.types()
        type_ids = balances_of(case.leave_type)
        days = [(day.leave_date, day.days) for day in counted]
        taken = taken_by_day(case.span.starts_on, days, self.clock.start_month)
        if not type_ids or not taken:
            return [], False
        employee_id = case.employee_id
        undecided = await self.accounts.undecided([employee_id], but=case.request_id)
        held = await self.accounts.held({employee_id: employment}, type_ids)
        effects, is_short = [], False
        for type_id in type_ids:
            account = held[employee_id, type_id].account
            asked = dict(undecided[employee_id, type_id])
            for on, worth in sorted(taken.items()):
                before = account.course(on, asked).balance
                effects.append(Effect(types[type_id], on, before, -worth))
                asked[on] = asked.get(on, NOTHING) + worth
            course = account.course(self.clock.last_day, asked)
            is_short = is_short or course.lowest_from(min(taken)) < NOTHING
        return effects, is_short


def _not_employed(employment: Employment, span: LeaveSpan, *, asks: bool) -> Refusal | None:
    """For all of it. Nobody asks while they are suspended."""
    left_on = employment.left_on
    has_left = left_on is not None and left_on < span.ends_on
    if employment.joined_on > span.starts_on or has_left or (asks and not employment.is_active):
        return Refusal(LeaveError.NOT_EMPLOYED)
    return None
