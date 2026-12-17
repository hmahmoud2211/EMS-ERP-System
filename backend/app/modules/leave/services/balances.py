"""What somebody has left (D-107): the sum of their ledger, kept nowhere else."""

import uuid
from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import Employment
from app.modules.leave.account import NOTHING, ByDay
from app.modules.leave.repositories.ledger import Holding
from app.modules.leave.rules import Rule
from app.modules.leave.schemas.balances import (
    BalanceFigures,
    ExpiringDays,
    LeaveBalance,
    LeaveBalances,
    LeaveTerms,
)
from app.modules.leave.schemas.settings import LeaveYearRead
from app.modules.leave.schemas.types import LeaveTypeRead
from app.modules.leave.services.accounts import Accounts, Held
from app.modules.leave.services.setup import LeaveClock
from app.modules.leave.years import add_months
from app.modules.organizations.interface import RecordStatus


class BalanceViews:
    """Of employees the caller may already see."""

    def __init__(
        self, session: AsyncSession, organization_id: uuid.UUID, clock: LeaveClock
    ) -> None:
        self.accounts = Accounts(session, organization_id, clock)
        self.clock = clock

    async def of(self, employed: Sequence[Employment]) -> list[LeaveBalances]:
        by_id = {each.summary.id: each for each in employed}
        held = await self.accounts.held(by_id)
        pending = await self.accounts.undecided(by_id)
        year = LeaveYearRead(starts_on=self.clock.year.start, ends_on=self.clock.year.end)
        return [
            LeaveBalances(
                employee=each.summary, year=year, balances=await self._of(each, held, pending)
            )
            for each in employed
        ]

    async def _of(
        self,
        employment: Employment,
        held: Mapping[Holding, Held],
        pending: Mapping[Holding, ByDay],
    ) -> list[LeaveBalance]:
        balances = []
        for type_id, leave_type in (await self.accounts.types()).items():
            holding = (employment.summary.id, type_id)
            book = await self.accounts.book(type_id, employment.branch_id)
            rule = book.on(self.clock.today)
            is_offered = rule is not None and leave_type.status == RecordStatus.ACTIVE
            figures = None
            if holding in held:
                figures = self._figures(held[holding], pending.get(holding, {}))
            if is_offered or (figures is not None and _has_any(figures)):
                balances.append(
                    LeaveBalance(
                        leave_type=LeaveTypeRead.model_validate(leave_type),
                        figures=figures,
                        terms=self._terms(rule, employment) if is_offered and rule else None,
                    )
                )
        return balances

    def _figures(self, held: Held, pending: ByDay) -> BalanceFigures:
        year, account = self.clock.year, held.account
        parts = (held.accrued, account.adjusted, account.taken, held.expired)

        def within(days: ByDay) -> Decimal:
            return sum((each for on, each in days.items() if year.start <= on <= year.end), NOTHING)

        before = [each for part in parts for on, each in part.items() if on < year.start]
        carried_over = sum(before, account.opening)
        granted, adjusted, used, expired = (within(part) for part in parts)
        return BalanceFigures(
            carried_over=carried_over,
            granted=granted,
            adjusted=adjusted,
            used=-used,
            expired=-expired,
            balance=carried_over + granted + adjusted + used + expired,
            pending=-within(pending),
            expiring=self._expiring(held),
        )

    def _expiring(self, held: Held) -> ExpiringDays | None:
        """As far as approved leave won't use it before."""
        course = held.account.course(self.clock.year.end)
        ahead: list[tuple[date, Decimal]] = [
            (on, -days) for on, days in course.expired.items() if on > self.clock.today
        ]
        return ExpiringDays(on=ahead[0][0], days=ahead[0][1]) if ahead else None

    def _terms(self, rule: Rule, employment: Employment) -> LeaveTerms:
        asked = self.clock.today + timedelta(days=rule.notice_days - rule.backdated_days)
        served = add_months(employment.joined_on, rule.available_after_months)
        return LeaveTerms(
            earliest_start=max(asked, served),
            max_days_per_request=rule.max_days_per_request,
            document_after_days=rule.document_after_days,
        )


def _has_any(figures: BalanceFigures) -> bool:
    parts = (figures.carried_over, figures.granted, figures.adjusted, figures.used)
    return any(part != NOTHING for part in (*parts, figures.pending))
