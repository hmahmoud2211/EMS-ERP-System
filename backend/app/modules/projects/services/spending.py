"""What a project has used of its budget (ACCOUNTING_RULES §6, D-137), each amount counted once:

- `committed`: ordered for it and still to come;
- `received`: came for it, until the ledger has it (postings from purchases come with Phase 7);
- `actual`: the costs that the ledger counts by its analytic account.

Nothing is posted here, and no exchange rate is guessed.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.interface import analytic_costs, rates_to_base
from app.modules.procurement.interface import OrderedFor, ordered_for
from app.modules.projects.models import PROJECT, Project
from app.modules.projects.services.budget_approval import approved_budget
from app.shared.repositories.records import RecordRepository
from app.shared.repositories.reference import get_currency
from app.shared.services.record_sources import BudgetQuestion, BudgetStanding
from app.shared.services.rounding import rounded

_NOTHING = Decimal(0)


@dataclass(frozen=True, slots=True)
class Spending:
    currency_code: str
    # None while an exchange rate is missing.
    committed: Decimal | None
    received: Decimal | None
    actual: Decimal
    missing_rates: tuple[str, ...]

    def left_of(self, budget: Decimal) -> Decimal | None:
        if self.committed is None or self.received is None:
            return None
        return budget - self.committed - self.received - self.actual


async def spending_of(
    session: AsyncSession, project: Project, *, but_request: uuid.UUID | None = None
) -> Spending:
    organization_id = project.organization_id
    ordered = await ordered_for(
        session, organization_id, PROJECT, project.id, but_request=but_request
    )
    on = datetime.now(UTC).date()
    base = await rates_to_base(
        session, organization_id, {each.currency_code for each in ordered}, on
    )
    actual = await analytic_costs(session, organization_id, project.analytic_account_id)
    missing = tuple(each.currency_code for each in ordered if each.currency_code not in base.rates)
    if missing:
        return Spending(base.base_currency, None, None, actual, missing)
    currency = await get_currency(session, base.base_currency)
    minor_units = currency.minor_units if currency is not None else 2

    def in_base(each: OrderedFor, amount: Decimal) -> Decimal:
        if each.currency_code == base.base_currency:
            return amount
        return rounded(amount * base.rates[each.currency_code], minor_units)

    return Spending(
        base.base_currency,
        sum((in_base(each, each.committed) for each in ordered), _NOTHING),
        sum((in_base(each, each.received) for each in ordered), _NOTHING),
        actual,
        (),
    )


async def project_budget(session: AsyncSession, question: BudgetQuestion) -> BudgetStanding | None:
    """The projects' budget provider (BUSINESS_WORKFLOWS B2), which purchases ask once projects are
    a source of theirs (P6-15). None without an approved budget, or without an exchange rate."""
    project = await RecordRepository(session, Project, question.organization_id).get(
        question.source_id
    )
    budget = await approved_budget(session, project) if project is not None else None
    if project is None or budget is None:
        return None
    spending = await spending_of(session, project, but_request=question.request_id)
    left = spending.left_of(budget.total)
    asked = await rates_to_base(
        session,
        question.organization_id,
        {question.currency_code},
        datetime.now(UTC).date(),
    )
    rate = asked.rates.get(question.currency_code)
    if left is None or rate is None:
        return None
    within = question.amount * rate <= left
    return BudgetStanding.WITHIN_BUDGET if within else BudgetStanding.OVER_BUDGET
