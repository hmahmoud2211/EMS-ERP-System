"""Whether an entry's lines may be what they say (ACCOUNTING_RULES I-8, I-9; D-095).

A draft is checked when it is saved, and again when it is posted: an account can stop being usable
in between. All the problems come back in one response, each on its line.
"""

import uuid
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, FieldErrorCode
from app.modules.finance.exceptions import FinanceError, finance_error
from app.modules.finance.models import Account, AnalyticAccount, FinancePartner, JournalLine
from app.modules.finance.repositories.entries import PostingReads
from app.modules.finance.repositories.records import RecordRepository
from app.modules.finance.services.common import problem
from app.modules.finance.services.conversion import fits
from app.modules.organizations.interface import CostCenter, find_all
from app.shared.models.reference import Currency
from app.shared.services.postings import Dimension, PostingKind
from app.shared.services.records import ReferenceCheck

_DIMENSION_COLUMNS: Mapping[Dimension, str] = {
    Dimension.COST_CENTER: "cost_center_id",
    Dimension.ANALYTIC_ACCOUNT: "analytic_account_id",
    Dimension.PARTNER: "finance_partner_id",
}


@dataclass(frozen=True)
class _References:
    accounts: Mapping[uuid.UUID, Account]
    currencies: Mapping[str, Currency]
    cost_centers: Mapping[uuid.UUID, CostCenter]
    analytic_accounts: Mapping[uuid.UUID, AnalyticAccount]
    partners: Mapping[uuid.UUID, FinancePartner]


class LineChecks:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def check(self, lines: Sequence[JournalLine], *, posting: bool = False) -> None:
        """`posting` also keeps the accounts as they are until the transaction ends."""
        references = await self._references(lines, share=posting)
        checks = ReferenceCheck()
        for index, line in enumerate(lines):
            field = f"lines.{index}"
            self._check_account(checks, field, line, references)
            self._check_amount(checks, field, line, references.currencies.get(line.currency_code))
            for name, records in (
                ("cost_center_id", references.cost_centers),
                ("analytic_account_id", references.analytic_accounts),
                ("finance_partner_id", references.partners),
            ):
                record_id = getattr(line, name)
                if record_id is not None:
                    checks.check(f"{field}.{name}", records.get(record_id))
        checks.raise_if_any()

    async def _references(self, lines: Sequence[JournalLine], *, share: bool) -> _References:
        accounts = RecordRepository(self.session, Account, self.organization_id)
        analytic = RecordRepository(self.session, AnalyticAccount, self.organization_id)
        partners = RecordRepository(self.session, FinancePartner, self.organization_id)
        reads = PostingReads(self.session, self.organization_id)
        return _References(
            await accounts.among({line.account_id for line in lines}, share=share),
            await reads.currencies({line.currency_code for line in lines}),
            await find_all(
                self.session, self.organization_id, CostCenter, line_ids(lines, "cost_center_id")
            ),
            await analytic.among(line_ids(lines, "analytic_account_id")),
            await partners.among(line_ids(lines, "finance_partner_id")),
        )

    @staticmethod
    def _check_account(
        checks: ReferenceCheck, field: str, line: JournalLine, references: _References
    ) -> None:
        account = checks.check(f"{field}.account_id", references.accounts.get(line.account_id))
        if account is None:
            return
        choice = FieldErrorCode.INVALID_CHOICE
        if not account.is_postable:
            checks.details.append(problem(f"{field}.account_id", choice, "not_postable"))
        if account.currency_code not in {None, line.currency_code}:
            params = {"currency": account.currency_code}
            name = f"{field}.currency_code"
            checks.details.append(problem(name, choice, "other_currency", params))

    @staticmethod
    def _check_amount(
        checks: ReferenceCheck, field: str, line: JournalLine, currency: Currency | None
    ) -> None:
        if currency is None:
            code = FieldErrorCode.INVALID_REFERENCE
            checks.details.append(field_detail(f"{field}.currency_code", code))
            return
        if not currency.is_active:
            code = FieldErrorCode.INACTIVE_REFERENCE
            checks.details.append(field_detail(f"{field}.currency_code", code))
        if not fits(line.amount_currency, currency.minor_units):
            side = "debit" if line.amount_currency > 0 else "credit"
            params = {"decimal_places": currency.minor_units}
            code = FieldErrorCode.OUT_OF_RANGE
            checks.details.append(problem(f"{field}.{side}", code, "too_precise", params))


def line_ids(lines: Collection[JournalLine], name: str) -> set[uuid.UUID]:
    return {value for line in lines if (value := getattr(line, name)) is not None}


def missing_dimensions(kind: PostingKind, lines: Collection[JournalLine]) -> AppError | None:
    """The error for a kind whose dimensions no line names (I-9)."""
    missing = [each for each in kind.requires if not line_ids(lines, _DIMENSION_COLUMNS[each])]
    if not missing:
        return None
    details = [
        field_detail(_DIMENSION_COLUMNS[each], FieldErrorCode.REQUIRED) for each in sorted(missing)
    ]
    return finance_error(FinanceError.DIMENSION_MISSING, details)
