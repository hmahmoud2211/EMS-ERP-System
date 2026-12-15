"""What other modules post and keep in the ledger (ACCOUNTING_RULES §3), through the interface."""

import uuid
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any, Final

import pytest
from sqlalchemy import func, select

from app.core.exceptions import AppError
from app.modules.finance import interface
from app.modules.finance.enums import AccountType, PeriodStatus
from app.modules.finance.events import ENTRY_POSTED
from app.modules.finance.interface import (
    AccountRole,
    EntryRef,
    PartnerKind,
    PostingLine,
    SourceRef,
    credit,
    debit,
)
from app.modules.finance.models import AnalyticAccount, FinancePartner, Journal, JournalEntry
from app.modules.finance.tests.support import DAY, Books, Ledger
from app.shared.services.postings import Dimension, JournalType, PostingKind
from tests.support.audit import audited_actions
from tests.support.events import latest_event

SALE: Final = PostingKind("test_sale", "crm", JournalType.SALES)
COUNTED: Final = PostingKind(
    "test_issue",
    "inventory",
    JournalType.SALES,
    requires=frozenset({Dimension.COST_CENTER, Dimension.PARTNER}),
)


@pytest.fixture
async def sales(ledger: Ledger) -> Ledger:
    """With a sales journal, and an account for each role that a sale names."""
    await ledger.books.journal(JournalType.SALES, code="SAL")
    await ledger.books.role("receivable", ledger.bank_id)
    await ledger.books.role(
        "revenue_services", await ledger.books.account(AccountType.INCOME, code="4100")
    )
    return ledger


def _lines(amount: str = "100.00", currency: str = "EGP") -> list[PostingLine]:
    return [
        debit(AccountRole.RECEIVABLE, Decimal(amount), currency),
        credit(AccountRole.REVENUE_SERVICES, Decimal(amount), currency),
    ]


async def _post(
    books: Books,
    source: SourceRef,
    lines: Sequence[PostingLine] | None = None,
    kind: PostingKind = SALE,
    **values: Any,
) -> EntryRef:
    defaults: dict[str, Any] = {
        "entry_date": DAY,
        "description": "Synthetic sale",
        "prepared_by": None,
    }
    return await interface.post(
        books.session,
        books.organization_id,
        source,
        kind,
        lines=_lines() if lines is None else lines,
        **defaults | values,
    )


async def _reverse(books: Books, source: SourceRef, **values: Any) -> EntryRef | None:
    defaults = {"reason": "Cancelled", "reversed_by": None}
    return await interface.reverse(
        books.session, books.organization_id, source, SALE, **defaults | values
    )


def _source() -> SourceRef:
    return SourceRef("crm.deal", uuid.uuid7())


async def _entries(books: Books) -> int:
    statement = select(func.count()).select_from(JournalEntry)
    mine = JournalEntry.organization_id == books.organization_id
    return (await books.session.execute(statement.where(mine))).scalar_one()


async def test_posts_a_documents_entry_by_account_role(sales: Ledger) -> None:
    books, source = sales.books, _source()
    user_id = await books.user()
    posted = await _post(books, source, prepared_by=user_id)
    assert (posted.number, posted.entry_date) == ("SAL-2027-00001", DAY)
    entry = await books.entry(posted.id)
    assert (entry.status, entry.posting_kind) == ("posted", "test_sale")
    assert entry.total == Decimal(100)
    assert (entry.source_type, entry.source_id) == ("crm.deal", source.id)
    assert (entry.prepared_by_id, entry.posted_by_id) == (user_id, user_id)
    lines = await books.lines(posted.id)
    sides = [(line.line_no, line.debit, line.credit) for line in lines]
    assert sides == [(1, Decimal(100), Decimal(0)), (2, Decimal(0), Decimal(100))]
    assert lines[0].account_id == sales.bank_id
    await books.session.commit()
    payload = (await latest_event(books.session, ENTRY_POSTED)).payload
    assert (payload.entry_id, payload.posting_kind) == (posted.id, "test_sale")
    assert (payload.source_type, payload.source_id) == ("crm.deal", source.id)


async def test_a_line_may_name_the_account_itself(sales: Ledger) -> None:
    """One of several bank accounts, for example."""
    lines = [
        debit(sales.expense_id, Decimal(5), "EGP", description="Synthetic"),
        credit(AccountRole.REVENUE_SERVICES, Decimal(5), "EGP"),
    ]
    posted = await _post(sales.books, _source(), lines)
    [line, _] = await sales.books.lines(posted.id)
    assert (line.account_id, line.description) == (sales.expense_id, "Synthetic")


async def test_the_same_document_is_posted_once(sales: Ledger) -> None:
    """I-6: asked again, also with other figures, it gives the entry there is."""
    source = _source()
    first = await _post(sales.books, source)
    again = await _post(sales.books, source, _lines("999.00"), entry_date=date(2027, 4, 1))
    assert again == first
    assert await _entries(sales.books) == 1


async def test_each_kind_of_a_document_has_its_own_entry(sales: Ledger) -> None:
    source = _source()
    other = PostingKind("test_fee", "crm", JournalType.GENERAL)
    first = await _post(sales.books, source)
    second = await _post(sales.books, source, kind=other)
    assert (first.number, second.number) == ("SAL-2027-00001", "GEN-2027-00001")


async def test_another_organizations_document_is_another_one(
    sales: Ledger, elsewhere: Books
) -> None:
    source = _source()
    await _post(sales.books, source)
    await elsewhere.year()
    await elsewhere.journal(JournalType.SALES, code="SAL")
    with pytest.raises(AppError) as refused:
        await _post(elsewhere, source)
    assert refused.value.code == "finance.account_role_unmapped"


async def test_a_reversed_document_can_be_posted_again(sales: Ledger) -> None:
    books, source = sales.books, _source()
    first = await _post(books, source)
    reversal = await _reverse(books, source, on=date(2027, 3, 12))
    assert reversal is not None
    assert (reversal.number, reversal.entry_date) == ("SAL-2027-00002", date(2027, 3, 12))
    entry = await books.entry(reversal.id)
    assert (entry.reversal_of_id, entry.source_id, entry.description) == (
        first.id,
        None,
        "Cancelled",
    )
    assert await _reverse(books, source) is None
    corrected = await _post(books, source, _lines("80.00"))
    assert corrected.number == "SAL-2027-00003"
    assert await _entries(books) == 3


async def test_nothing_posted_is_nothing_to_reverse(sales: Ledger) -> None:
    assert await _reverse(sales.books, _source()) is None


async def test_the_dual_control_amount_is_for_manual_entries(sales: Ledger) -> None:
    """A document has its own approval (SoD)."""
    user_id = await sales.books.user()
    assert (await _post(sales.books, _source(), prepared_by=user_id)).number == "SAL-2027-00001"


async def _refusal(books: Books, *args: Any, **values: Any) -> AppError:
    with pytest.raises(AppError) as refused:
        async with books.session.begin_nested():
            await _post(books, _source(), *args, **values)
    return refused.value


async def test_says_what_is_missing(sales: Ledger) -> None:
    books = sales.books
    lines = [
        debit(AccountRole.GRNI, Decimal(1), "EGP"),
        credit(AccountRole.CASH, Decimal(1), "EGP"),
        debit(AccountRole.RECEIVABLE, Decimal(1), "EGP"),
    ]
    unmapped = await _refusal(books, lines)
    assert unmapped.code == "finance.account_role_unmapped"
    assert [detail.field for detail in unmapped.details] == ["cash", "grni"]

    bank = await _refusal(books, kind=PostingKind("test_fee", "crm", JournalType.BANK))
    assert bank.code == "finance.journal_missing"
    assert bank.details[0].params == {"type": "bank"}

    assert (await _refusal(books, _lines(currency="USD"))).code == "finance.exchange_rate_missing"
    assert (await _refusal(books, [_lines()[0]])).code == "finance.unbalanced_entry"
    assert (await _refusal(books, [])).code == "finance.unbalanced_entry"
    assert (await _refusal(books, entry_date=date(2031, 1, 1))).code == "finance.no_period"
    await books.lock(status=PeriodStatus.LOCKED)
    assert (await _refusal(books)).code == "period_locked"
    assert await _entries(books) == 0


async def test_a_default_journal_of_another_organization_is_no_default(
    books: Books, elsewhere: Books
) -> None:
    await books.year()
    await elsewhere.journal(JournalType.SALES)
    assert (await _refusal(books)).code == "finance.journal_missing"


async def test_a_kind_names_the_dimensions_it_needs(sales: Ledger) -> None:
    """I-9."""
    books = sales.books
    missing = await _refusal(books, kind=COUNTED)
    assert missing.code == "finance.dimension_missing"
    assert [detail.field for detail in missing.details] == ["cost_center_id", "finance_partner_id"]
    lines = [
        debit(
            AccountRole.RECEIVABLE,
            Decimal(1),
            "EGP",
            cost_center_id=books.records.cost_center_id,
            finance_partner_id=await books.partner(),
        ),
        credit(AccountRole.REVENUE_SERVICES, Decimal(1), "EGP"),
    ]
    assert (await _post(books, _source(), lines, COUNTED)).number == "SAL-2027-00001"


async def test_posting_never_commits(sales: Ledger) -> None:
    """I-7: without its document, the entry isn't there either."""
    books = sales.books
    savepoint = await books.session.begin_nested()
    await _post(books, _source())
    await savepoint.rollback()
    assert await _entries(books) == 0
    assert (await _post(books, _source())).number == "SAL-2027-00001"


@pytest.mark.parametrize("amount", [Decimal(0), Decimal(-1)])
def test_a_side_is_never_negative(amount: Decimal) -> None:
    for side in (debit, credit):
        with pytest.raises(ValueError, match="above zero"):
            side(AccountRole.BANK, amount, "EGP")


@pytest.mark.parametrize("entity_type", ["deal", "crm.deal.line", "CRM.deal", ""])
def test_a_source_is_named_as_in_the_audit_trail(entity_type: str) -> None:
    with pytest.raises(ValueError, match=r"<module>\.<entity>"):
        SourceRef(entity_type, uuid.uuid7())


async def test_the_default_journal_is_the_kinds(sales: Ledger) -> None:
    spare = await sales.books.journal(JournalType.SALES, code="AAA", is_default=False)
    posted = await _post(sales.books, _source())
    entry = await sales.books.entry(posted.id)
    journal = await sales.books.session.get_one(Journal, entry.journal_id)
    assert (journal.code, journal.id != spare) == ("SAL", True)


async def test_keeps_a_projects_analytic_account_up_to_date(books: Books, elsewhere: Books) -> None:
    source = SourceRef("projects.project", uuid.uuid7())

    async def keep(organization: Books, **values: Any) -> uuid.UUID:
        details = {"code": "P-1", "name_en": "Synthetic plant", "name_ar": None}
        return await interface.keep_analytic_account(
            books.session, organization.organization_id, source, **details | values
        )

    account_id = await keep(books)
    assert await keep(books, name_ar="محطة", code="P-01", is_active=False) == account_id
    account = await books.session.get_one(AnalyticAccount, account_id, populate_existing=True)
    facts = (account.code, account.name_en, account.name_ar, account.status, account.version)
    assert facts == ("P-01", "Synthetic plant", "محطة", "inactive", 2)
    assert await keep(elsewhere) != account_id
    await books.session.commit()
    actions = await audited_actions(books.session, "finance.analytic_account", account_id)
    assert actions == ["finance.analytic_account.created", "finance.analytic_account.updated"]


async def test_a_company_can_be_a_customer_and_a_supplier(books: Books) -> None:
    source = SourceRef("crm.company", uuid.uuid7())

    async def keep(kind: PartnerKind, name: str) -> uuid.UUID:
        return await interface.keep_partner(
            books.session, books.organization_id, kind, source, name_en=name, name_ar=None
        )

    customer = await keep(PartnerKind.CUSTOMER, "Synthetic")
    supplier = await keep(PartnerKind.SUPPLIER, "Synthetic")
    assert customer != supplier
    assert await keep(PartnerKind.CUSTOMER, "Renamed") == customer
    partner = await books.session.get_one(FinancePartner, customer, populate_existing=True)
    assert (partner.name_en, partner.partner_kind, partner.status) == (
        "Renamed",
        "customer",
        "active",
    )


async def test_a_record_without_a_name_is_refused(books: Books) -> None:
    with pytest.raises(AppError) as refused:
        await interface.keep_partner(
            books.session,
            books.organization_id,
            PartnerKind.EMPLOYEE,
            _source(),
            name_en=None,
            name_ar=None,
        )
    assert refused.value.code == "validation_error"
