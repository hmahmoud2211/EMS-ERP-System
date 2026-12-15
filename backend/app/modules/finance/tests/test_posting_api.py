"""Posting manual entries: the ledger's invariants (ACCOUNTING_RULES §1), and SoD-02."""

import uuid
from datetime import date
from decimal import Decimal
from typing import Any

import httpx
import pytest
from sqlalchemy import select

from app.modules.finance.enums import PeriodStatus
from app.modules.finance.events import ENTRY_POSTED
from app.modules.finance.models import Account, Journal
from app.modules.finance.permissions import ENTRIES_POST
from app.modules.finance.tests.support import DAY, ENTRIES, Books, Ledger, Line
from app.modules.organizations.interface import CostCenter, Organization
from app.shared.models.audit import AuditEvent
from app.shared.models.reference import Currency
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.events import latest_event

type Client = httpx.AsyncClient


async def _post(
    client: Client, caller: Caller, entry_id: uuid.UUID, version: int = 1
) -> httpx.Response:
    url = f"{ENTRIES}/{entry_id}/actions/post"
    return await client.post(url, headers=caller.headers, json={"version": version})


async def test_posts_a_balanced_entry(client: Client, accountant: Caller, ledger: Ledger) -> None:
    entry_id = await ledger.books.draft(ledger.journal_id, ledger.sale("100.10"))
    response = await _post(client, accountant, entry_id)
    assert response.status_code == 200, response.text
    entry = response.json()
    facts = {name: entry[name] for name in ("number", "status", "total", "version", "can_update")}
    assert facts == {
        "number": "GEN-2027-00001",
        "status": "posted",
        "total": "100.1000",
        "version": 2,
        "can_update": False,
    }
    assert entry["posted_by"]["id"] == str(accountant.user_id)
    assert entry["posted_at"] is not None
    sides = [
        (line["exchange_rate"], line["base_debit"], line["base_credit"]) for line in entry["lines"]
    ]
    assert sides == [("1.00000000", "100.1000", "0.0000"), ("1.00000000", "0.0000", "100.1000")]
    stored = await ledger.books.entry(entry_id)
    assert stored.accounting_period_id == await ledger.books.period_id()


async def test_tells_the_audit_trail_and_other_modules(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    entry_id = await ledger.books.draft(ledger.journal_id, ledger.sale("100.10"))
    await _post(client, accountant, entry_id)
    session = ledger.books.session
    event = await latest_event(session, ENTRY_POSTED)
    assert (event.aggregate_id, event.organization_id) == (entry_id, ledger.books.organization_id)
    assert (event.payload.entry_id, event.payload.posting_kind) == (entry_id, "manual")
    statement = select(AuditEvent.details).where(
        AuditEvent.entity_id == entry_id, AuditEvent.action == "finance.journal_entry.posted"
    )
    details = (await session.execute(statement)).scalar_one()
    assert details == {"number": "GEN-2027-00001", "total": "100.10"}


async def test_each_journal_counts_without_gaps(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """I-10. A posting that fails gives its number back, and drafts take none."""
    books = ledger.books
    adjusting = await books.journal(is_default=False, code="ADJ")
    numbers = []
    for journal_id, lines in (
        (ledger.journal_id, ledger.sale()),
        (ledger.journal_id, [Line(ledger.bank_id, "5.00"), Line(ledger.capital_id, "-4.00")]),
        (adjusting, ledger.sale()),
        (ledger.journal_id, ledger.sale()),
    ):
        response = await _post(client, accountant, await books.draft(journal_id, lines))
        numbers.append(response.json().get("number"))
    assert numbers == ["GEN-2027-00001", None, "ADJ-2027-00001", "GEN-2027-00002"]


@pytest.mark.parametrize(
    ("amounts", "debit", "credit"),
    [
        (("100.00", "-99.99"), "100.00", "99.99"),
        (("100.00",), "100.00", "0"),
        (("100.00", "50.00"), "150.00", "0"),
    ],
)
async def test_an_entry_must_balance(
    client: Client,
    accountant: Caller,
    ledger: Ledger,
    amounts: tuple[str, ...],
    debit: str,
    credit: str,
) -> None:
    """I-1."""
    lines = [Line(ledger.bank_id, amount) for amount in amounts]
    entry_id = await ledger.books.draft(ledger.journal_id, lines)
    response = await _post(client, accountant, entry_id)
    assert error_code(response) == (422, "finance.unbalanced_entry")
    [detail] = response.json()["error"]["details"]
    assert detail["field"] == "lines"
    assert Decimal(detail["params"]["debit"]) == Decimal(debit)
    assert Decimal(detail["params"]["credit"]) == Decimal(credit)
    assert (await ledger.books.entry(entry_id)).status == "draft"


@pytest.mark.parametrize("status", [PeriodStatus.LOCKED, PeriodStatus.CLOSED])
async def test_nothing_is_posted_into_a_period_that_is_not_open(
    client: Client, accountant: Caller, ledger: Ledger, status: PeriodStatus
) -> None:
    """I-5."""
    books = ledger.books
    entry_id = await books.draft(ledger.journal_id, ledger.sale())
    await books.lock(status=status)
    assert error_code(await _post(client, accountant, entry_id)) == (409, "period_locked")
    april = await books.draft(ledger.journal_id, ledger.sale(), entry_date=date(2027, 4, 1))
    assert (await _post(client, accountant, april)).status_code == 200


async def test_nothing_is_posted_outside_the_fiscal_years(
    client: Client, accountant: Caller, ledger: Ledger, elsewhere: Books
) -> None:
    await elsewhere.year(2028)
    entry_date = date(2028, 1, 1)
    entry_id = await ledger.books.draft(ledger.journal_id, ledger.sale(), entry_date=entry_date)
    assert error_code(await _post(client, accountant, entry_id)) == (409, "finance.no_period")


async def test_converts_at_the_rate_of_the_entrys_day(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    books = ledger.books
    await books.rate("USD", "50.125")
    await books.rate("USD", "99", DAY.replace(day=11))
    lines = [
        Line(ledger.bank_id, "10.01", "USD"),
        Line(ledger.expense_id, "0.25"),
        Line(ledger.capital_id, "-502.00"),
    ]
    entry = (await _post(client, accountant, await books.draft(ledger.journal_id, lines))).json()
    assert entry["total"] == "502.0000"
    dollars = entry["lines"][0]
    assert (dollars["debit"], dollars["exchange_rate"], dollars["base_debit"]) == (
        "10.0100",
        "50.12500000",
        "501.7500",
    )


async def test_rounding_never_unbalances_what_balances_in_its_own_currency(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    await ledger.books.rate("USD", "50.125")
    lines = [Line(ledger.bank_id, "1.01", "USD") for _ in range(3)]
    lines.append(Line(ledger.capital_id, "-3.03", "USD"))
    entry_id = await ledger.books.draft(ledger.journal_id, lines)
    entry = (await _post(client, accountant, entry_id)).json()
    assert entry["total"] == "151.8900"
    assert entry["lines"][3]["base_credit"] == "151.8900"


async def test_no_rate_is_guessed(
    client: Client, accountant: Caller, ledger: Ledger, elsewhere: Books
) -> None:
    """§7: not the day before's, and not another organization's."""
    books = ledger.books
    await books.rate("USD", "50", DAY.replace(day=9))
    await elsewhere.rate("USD", "50")
    entry_id = await books.draft(
        ledger.journal_id,
        [*ledger.sale("5.00"), *ledger.sale("7.00", "USD"), *ledger.sale("7.00", "EUR")],
    )
    response = await _post(client, accountant, entry_id)
    assert error_code(response) == (409, "finance.exchange_rate_missing")
    assert field_errors(response) == {
        (f"lines.{index}.currency_code", "invalid_reference") for index in (2, 3, 4, 5)
    }
    first = response.json()["error"]["details"][0]
    assert first["message"] == "There is no exchange rate for USD on 2027-03-10."


async def test_what_the_lines_name_is_checked_again(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """It may have been switched off since the draft was saved (I-8)."""
    books = ledger.books
    details = {"cost_center_id": books.records.cost_center_id}
    lines = [
        Line(ledger.bank_id, "5.00", details=details),
        Line(ledger.capital_id, "-5.00", "OMR"),
    ]
    entry_id = await books.draft(ledger.journal_id, lines)
    await books.change(Account, ledger.bank_id, status="inactive")
    await books.change(CostCenter, books.records.cost_center_id, status="inactive")
    currency = await books.session.get_one(Currency, "OMR")
    currency.is_active = False
    await books.session.commit()
    response = await _post(client, accountant, entry_id)
    assert field_errors(response) == {
        ("lines.0.account_id", "inactive_reference"),
        ("lines.0.cost_center_id", "inactive_reference"),
        ("lines.1.currency_code", "inactive_reference"),
    }


async def test_an_inactive_journal_posts_nothing(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    journal_id = await ledger.books.journal(is_default=False)
    entry_id = await ledger.books.draft(journal_id, ledger.sale())
    await ledger.books.change(Journal, journal_id, status="inactive")
    response = await _post(client, accountant, entry_id)
    assert field_errors(response) == {("journal_id", "inactive_reference")}


async def test_an_entry_is_posted_once(client: Client, accountant: Caller, ledger: Ledger) -> None:
    entry_id = await ledger.books.draft(ledger.journal_id, ledger.sale())
    assert error_code(await _post(client, accountant, entry_id, 5)) == (409, "version_conflict")
    assert (await _post(client, accountant, entry_id)).status_code == 200
    again = await _post(client, accountant, entry_id, 2)
    assert error_code(again) == (409, "invalid_state_transition")


@pytest.mark.parametrize(
    ("threshold", "amount", "allowed"),
    [
        (None, "0.01", False),
        ("100", "100.00", True),
        ("100", "100.01", False),
        ("0", "0.01", False),
    ],
)
async def test_whoever_prepared_an_entry_posts_it_only_up_to_the_amount(
    client: Client, ledger: Ledger, threshold: str | None, amount: str, allowed: bool
) -> None:
    """SoD-02."""
    books = ledger.books
    preparer = books.caller(ENTRIES_POST, user_id=await books.user())
    await books.threshold(threshold)
    entry_id = await books.draft(
        ledger.journal_id, ledger.sale(amount), prepared_by=preparer.user_id
    )
    response = await _post(client, preparer, entry_id)
    if allowed:
        assert response.json()["status"] == "posted"
        return
    assert error_code(response) == (403, "finance.dual_control")
    colleague = books.caller(ENTRIES_POST)
    assert (await _post(client, colleague, entry_id)).json()["number"] == "GEN-2027-00001"


async def test_without_settings_two_people_are_needed(client: Client, ledger: Ledger) -> None:
    books = ledger.books
    preparer = books.caller(ENTRIES_POST, user_id=await books.user())
    entry_id = await books.draft(ledger.journal_id, ledger.sale(), prepared_by=preparer.user_id)
    assert error_code(await _post(client, preparer, entry_id)) == (403, "finance.dual_control")


async def test_the_amount_is_in_the_base_currency(client: Client, ledger: Ledger) -> None:
    """Two dollars are more than a hundred pounds here."""
    books = ledger.books
    preparer = books.caller(ENTRIES_POST, user_id=await books.user())
    await books.threshold("100")
    await books.rate("USD", "50.5")
    small, large = [
        await books.draft(
            ledger.journal_id, ledger.sale(amount, "USD"), prepared_by=preparer.user_id
        )
        for amount in ("1.98", "1.99")
    ]
    assert (await _post(client, preparer, small)).json()["total"] == "99.9900"
    assert error_code(await _post(client, preparer, large)) == (403, "finance.dual_control")


async def test_a_base_currency_without_decimals(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    books = ledger.books
    await books.change(Organization, books.organization_id, base_currency_code="JPY")
    await books.rate("USD", "149.5")
    entry_id = await books.draft(ledger.journal_id, ledger.sale("1.01", "USD"))
    entry = (await _post(client, accountant, entry_id)).json()
    assert entry["total"] == "151.0000"


async def test_every_posted_line_adds_up_to_nothing(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """The trial balance (§14)."""
    books = ledger.books
    await books.rate("USD", "50.125")
    entries = [ledger.sale("0.01"), ledger.sale("33.33", "USD"), ledger.sale("7.77")]
    balance = Decimal(0)
    for lines in entries:
        entry: dict[str, Any] = (
            await _post(client, accountant, await books.draft(ledger.journal_id, lines))
        ).json()
        balance += sum(
            Decimal(line["base_debit"]) - Decimal(line["base_credit"]) for line in entry["lines"]
        )
    assert balance == 0
