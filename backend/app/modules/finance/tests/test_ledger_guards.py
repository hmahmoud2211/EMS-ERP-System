"""What the database refuses, whoever asks (ACCOUNTING_RULES I-1, I-4, I-5).

These tests write to the tables directly, as code that skips the services would. The application
role has the privileges: the triggers of the migration are what stops it.
"""

import uuid
from decimal import Decimal
from typing import Any

import pytest
from sqlalchemy import create_engine, delete, insert, select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.pool import NullPool

from app.modules.finance.models import JournalEntry, JournalLine
from app.modules.finance.services.reversal import ReversalService
from app.modules.finance.tests.support import DAY, Books, Ledger, Line
from tests.support.database import DatabaseUrls

NEVER_CHANGES = "42501"  # insufficient_privilege
BROKEN_RULE = "23514"  # check_violation


async def _refused(books: Books, statement: Any, **values: Any) -> tuple[str, str]:
    """The SQLSTATE and the message of a statement that the database refuses."""
    with pytest.raises(DBAPIError) as caught:
        async with books.session.begin_nested():
            await books.session.execute(statement, values)
    error: Any = caught.value.orig
    return error.sqlstate, error.diag.message_primary


@pytest.fixture
async def posted(ledger: Ledger) -> uuid.UUID:
    return await ledger.books.posted(ledger.journal_id, ledger.sale())


@pytest.fixture
async def ready(ledger: Ledger) -> uuid.UUID:
    """A draft whose lines already have their base amounts, as just before it is posted."""
    entry_id = await ledger.books.draft(ledger.journal_id, ledger.sale())
    for amount, side, other in ((100, "debit", "credit"), (-100, "credit", "debit")):
        line = JournalLine.journal_entry_id == entry_id, JournalLine.amount_currency == amount
        values = {side: 100, other: 0, "exchange_rate": 1}
        await ledger.books.session.execute(update(JournalLine).where(*line).values(**values))
    await ledger.books.session.commit()
    return entry_id


async def _as_posted(books: Books, **overrides: Any) -> dict[str, Any]:
    values = {
        "status": "posted",
        "number": "GEN-2027-00009",
        "accounting_period_id": await books.period_id(),
        "total": Decimal(100),
        "posted_at": text("now()"),
    }
    return values | overrides


def _entry(entry_id: uuid.UUID, **values: Any) -> Any:
    return update(JournalEntry).where(JournalEntry.id == entry_id).values(**values)


def _lines(entry_id: uuid.UUID, **values: Any) -> Any:
    return update(JournalLine).where(JournalLine.journal_entry_id == entry_id).values(**values)


async def test_an_entry_that_is_right_is_posted(ledger: Ledger, ready: uuid.UUID) -> None:
    """What the other tests leave out one by one is enough together."""
    await ledger.books.session.execute(_entry(ready, **await _as_posted(ledger.books)))
    assert (await ledger.books.entry(ready)).status == "posted"


@pytest.mark.parametrize("status", ["posted", "reversed"])
async def test_an_entry_starts_as_a_draft(ledger: Ledger, status: str) -> None:
    values = await _as_posted(ledger.books, status=status) | {
        "id": uuid.uuid7(),
        "organization_id": ledger.books.organization_id,
        "journal_id": ledger.journal_id,
        "entry_date": DAY,
        "description": "Synthetic",
        "posting_kind": "manual",
    }
    state, message = await _refused(ledger.books, insert(JournalEntry).values(**values))
    assert (state, message) == (BROKEN_RULE, "a journal entry starts as a draft")


@pytest.mark.parametrize(
    ("statements", "total"),
    [
        (["DELETE FROM journal_lines WHERE journal_entry_id = :id"], 100),
        (["DELETE FROM journal_lines WHERE journal_entry_id = :id AND line_no = 2"], 100),
        (["UPDATE journal_lines SET credit = 99 WHERE line_no = 2 AND journal_entry_id = :id"],
         100),
        ([], 99),
        (
            [
                "UPDATE journal_lines SET debit = NULL, credit = NULL, exchange_rate = NULL"
                " WHERE journal_entry_id = :id"
            ],
            0,
        ),
    ],
    ids=["no lines", "one line", "unequal sides", "another total", "not converted"],
)  # fmt: skip
async def test_a_posted_entry_balances(
    ledger: Ledger, ready: uuid.UUID, statements: list[str], total: int
) -> None:
    for statement in statements:
        await ledger.books.session.execute(text(statement), {"id": ready})
    values = await _as_posted(ledger.books, total=Decimal(total))
    state, message = await _refused(ledger.books, _entry(ready, **values))
    assert (state, message) == (BROKEN_RULE, "a posted journal entry must balance")


async def test_one_line_that_is_not_converted_is_enough_to_refuse(
    ledger: Ledger, ready: uuid.UUID
) -> None:
    """Nulls don't count in a sum: the sides would look equal without it."""
    keys = {"organization_id": ledger.books.organization_id, "journal_entry_id": ready}
    line = {"line_no": 3, "account_id": ledger.bank_id, "currency_code": "EGP"}
    values = {"id": uuid.uuid7(), "amount_currency": 5, **line, **keys}
    await ledger.books.session.execute(insert(JournalLine).values(**values))
    posting = _entry(ready, **await _as_posted(ledger.books))
    assert (await _refused(ledger.books, posting))[1] == "a posted journal entry must balance"


async def test_a_period_is_open_and_holds_the_date(ledger: Ledger, ready: uuid.UUID) -> None:
    """I-5."""
    books = ledger.books
    april = await books.period_id(DAY.replace(month=4))
    refusal = (BROKEN_RULE, "the period of a journal entry must be open and hold its date")
    wrong = _entry(ready, **await _as_posted(books, accounting_period_id=april))
    assert await _refused(books, wrong) == refusal
    await books.lock()
    assert await _refused(books, _entry(ready, **await _as_posted(books))) == refusal


@pytest.mark.parametrize(
    "values",
    [
        {"status": "draft"},
        {"status": "draft", "number": None, "total": None, "posted_at": None,
         "posted_by_id": None, "accounting_period_id": None},
        {"description": "Changed"},
        {"entry_date": DAY.replace(day=11)},
        {"number": "GEN-2027-00077"},
        {"total": Decimal(1)},
        {"posting_kind": "other"},
        {"updated_at": text("now() + interval '1 day'")},
        {"status": "reversed"},
    ],
    ids=" ".join,
)  # fmt: skip
async def test_a_posted_entry_never_changes(
    ledger: Ledger, posted: uuid.UUID, values: dict[str, Any]
) -> None:
    """I-4. Not even to `reversed`, without an entry that reverses it."""
    state, message = await _refused(ledger.books, _entry(posted, **values))
    assert state == NEVER_CHANGES
    assert message == "a posted journal entry never changes: reverse it"


async def test_a_posted_entry_is_never_deleted(ledger: Ledger, posted: uuid.UUID) -> None:
    statement = delete(JournalEntry).where(JournalEntry.id == posted)
    assert (await _refused(ledger.books, statement))[0] == NEVER_CHANGES


async def test_reversing_changes_the_status_and_nothing_else(
    ledger: Ledger, posted: uuid.UUID
) -> None:
    """Once there is an entry that reverses it. After that, not even the status changes."""
    books = ledger.books
    await books.draft(ledger.journal_id, [], reversal_of_id=posted)
    more = _entry(posted, status="reversed", description="Changed")
    assert (await _refused(books, more))[0] == NEVER_CHANGES
    await books.session.execute(_entry(posted, status="reversed", version=3))
    for statement in (
        _entry(posted, status="posted"),
        _entry(posted, version=4),
        delete(JournalEntry).where(JournalEntry.id == posted),
    ):
        assert (await _refused(books, statement))[0] == NEVER_CHANGES


async def test_a_draft_is_never_reversed(ledger: Ledger, ready: uuid.UUID) -> None:
    await ledger.books.draft(ledger.journal_id, [], reversal_of_id=ready)
    values = await _as_posted(ledger.books, status="reversed")
    state, message = await _refused(ledger.books, _entry(ready, **values))
    assert (state, message) == (BROKEN_RULE, "only a posted journal entry can be reversed")


LINES_NEVER_CHANGE = "the lines of a posted journal entry never change"
ONLY_DRAFTS = "only a draft journal entry takes lines"


async def test_the_lines_of_a_posted_entry_never_change(ledger: Ledger, posted: uuid.UUID) -> None:
    books = ledger.books
    draft = await books.draft(ledger.journal_id, [Line(ledger.bank_id, "1.00")])
    keys = {"organization_id": books.organization_id, "journal_entry_id": posted}
    line = {"line_no": 9, "account_id": ledger.bank_id, "currency_code": "EGP"}
    added = insert(JournalLine).values(id=uuid.uuid7(), amount_currency=1, **line, **keys)
    cases = [
        (added, ONLY_DRAFTS),
        (_lines(posted, description="x"), LINES_NEVER_CHANGE),
        (_lines(posted, journal_entry_id=draft), LINES_NEVER_CHANGE),
        (_lines(draft, journal_entry_id=posted), ONLY_DRAFTS),
        (
            delete(JournalLine).where(JournalLine.journal_entry_id == posted),
            LINES_NEVER_CHANGE,
        ),
    ]
    for statement, message in cases:
        assert await _refused(books, statement) == (NEVER_CHANGES, message)


async def test_the_lines_of_a_reversed_entry_never_change(
    ledger: Ledger, posted: uuid.UUID
) -> None:
    books = ledger.books
    service = ReversalService(books.session, books.organization_id)
    reversal = await service.reverse(await books.entry(posted), "Synthetic", None, None)
    await books.session.commit()
    for entry_id in (posted, reversal.id):
        assert (await _refused(books, _lines(entry_id, description="x")))[0] == NEVER_CHANGES


@pytest.mark.parametrize("table", ["journal_entries", "journal_lines"])
async def test_the_ledger_is_never_emptied(ledger: Ledger, table: str) -> None:
    state, _ = await _refused(ledger.books, text(f"TRUNCATE {table} CASCADE"))
    assert state == NEVER_CHANGES


@pytest.mark.parametrize("table", ["journal_entries", "journal_lines"])
def test_not_even_the_owner_empties_the_ledger(test_database: DatabaseUrls, table: str) -> None:
    """The application's role may not empty any table. The trigger stops the role that owns them."""
    engine = create_engine(test_database.owner_url, poolclass=NullPool)
    with engine.connect() as connection, pytest.raises(DBAPIError) as caught:
        connection.execute(text(f"TRUNCATE {table} CASCADE"))
    error: Any = caught.value.orig
    assert error.diag.message_primary == f"{table} is append-only"


async def test_a_draft_goes_with_its_lines(ledger: Ledger, ready: uuid.UUID) -> None:
    books = ledger.books
    await books.session.execute(delete(JournalEntry).where(JournalEntry.id == ready))
    statement = select(JournalLine.id).where(JournalLine.journal_entry_id == ready)
    assert (await books.session.execute(statement)).all() == []
