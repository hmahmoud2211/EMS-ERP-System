"""Reversing an entry by hand, the only correction of a posted one (ACCOUNTING_RULES §4)."""

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import pytest
from sqlalchemy import select

from app.modules.finance.enums import AccountType
from app.modules.finance.events import ENTRY_REVERSED
from app.modules.finance.models import Account, ExchangeRate, Journal
from app.modules.finance.tests.support import DAY, ENTRIES, Ledger, Line
from app.modules.organizations.interface import Organization
from app.shared.models.audit import AuditEvent
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.events import latest_event

type Client = httpx.AsyncClient


async def _reverse(
    client: Client, caller: Caller, entry_id: uuid.UUID, version: int = 2, **values: Any
) -> httpx.Response:
    body = {"version": version, "reason": "Entered twice"} | values
    url = f"{ENTRIES}/{entry_id}/actions/reverse"
    return await client.post(url, headers=caller.headers, json=body)


async def _read(client: Client, caller: Caller, entry_id: Any) -> dict[str, Any]:
    body: dict[str, Any] = (
        await client.get(f"{ENTRIES}/{entry_id}", headers=caller.headers)
    ).json()
    return body


async def test_posts_the_entry_that_undoes_it(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    books = ledger.books
    await books.rate("USD", "50.125")
    details = {
        "cost_center_id": books.records.cost_center_id,
        "analytic_account_id": await books.analytic_account(),
        "finance_partner_id": await books.partner(),
        "description": "March",
    }
    lines = [
        Line(ledger.expense_id, "1.01", "USD", details),
        Line(ledger.bank_id, "-50.63"),
    ]
    original_id = await books.posted(ledger.journal_id, lines)
    response = await _reverse(client, accountant, original_id)
    assert response.status_code == 200, response.text

    reversal, original = response.json(), await _read(client, accountant, original_id)
    assert (original["status"], original["version"]) == ("reversed", 3)
    assert original["reversed_by"]["id"] == reversal["id"]
    facts = {
        name: reversal[name]
        for name in ("number", "status", "posting_kind", "description", "entry_date", "total")
    }
    assert facts == {
        "number": "GEN-2027-00002",
        "status": "posted",
        "posting_kind": "reversal",
        "description": "Entered twice",
        "entry_date": DAY.isoformat(),
        "total": "50.6300",
    }
    assert reversal["reversal_of"] == {
        "id": str(original_id),
        "number": "GEN-2027-00001",
        "entry_date": DAY.isoformat(),
    }
    assert reversal["prepared_by"]["id"] == str(accountant.user_id)
    assert reversal["posted_by"]["id"] == str(accountant.user_id)
    swapped = {"debit": "credit", "credit": "debit"}
    swapped |= {f"base_{side}": f"base_{other}" for side, other in swapped.items()}
    expected = [
        {swapped.get(name, name): value for name, value in line.items()}
        for line in original["lines"]
    ]
    assert reversal["lines"] == expected


async def test_the_rates_are_those_of_the_original(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """The two add up to nothing, whatever the rate is by now, and also without one."""
    books = ledger.books
    rate_id = await books.rate("USD", "50")
    entry_id = await books.posted(ledger.journal_id, ledger.sale("2.00", "USD"))
    await books.session.delete(await books.session.get_one(ExchangeRate, rate_id))
    await books.session.commit()
    reversal = (await _reverse(client, accountant, entry_id)).json()
    assert reversal["total"] == "100.0000"
    balance = [
        Decimal(line.debit or 0) - Decimal(line.credit or 0)
        for each in (entry_id, uuid.UUID(reversal["id"]))
        for line in await books.lines(each)
    ]
    assert balance == [100, -100, -100, 100]


async def test_tells_the_audit_trail_and_other_modules(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    entry_id = await ledger.books.posted(ledger.journal_id, ledger.sale())
    reversal = (await _reverse(client, accountant, entry_id)).json()
    session = ledger.books.session
    event = await latest_event(session, ENTRY_REVERSED)
    assert event.aggregate_id == entry_id
    assert event.payload.entry_id == entry_id
    assert event.payload.reversal_id == uuid.UUID(reversal["id"])
    statement = select(AuditEvent.details).where(
        AuditEvent.entity_id == entry_id, AuditEvent.action == "finance.journal_entry.reversed"
    )
    details = (await session.execute(statement)).scalar_one()
    assert details == {"number": "GEN-2027-00001", "reversed_by": "GEN-2027-00002"}


async def test_an_entry_is_reversed_once(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    entry_id = await ledger.books.posted(ledger.journal_id, ledger.sale())
    assert error_code(await _reverse(client, accountant, entry_id, 1)) == (409, "version_conflict")
    reversal = (await _reverse(client, accountant, entry_id)).json()
    again = await _reverse(client, accountant, entry_id, 3)
    assert error_code(again) == (409, "invalid_state_transition")
    chained = await _reverse(client, accountant, reversal["id"], reversal["version"])
    assert error_code(chained) == (409, "finance.is_a_reversal")


async def test_a_draft_is_deleted_rather_than_reversed(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    entry_id = await ledger.books.draft(ledger.journal_id, ledger.sale())
    response = await _reverse(client, accountant, entry_id, 1)
    assert error_code(response) == (409, "invalid_state_transition")


async def test_another_modules_entry_is_corrected_there(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    source = {"source_type": "crm.deal", "source_id": uuid.uuid7(), "posting_kind": "test_sale"}
    entry_id = await ledger.books.posted(ledger.journal_id, ledger.sale(), **source)
    response = await _reverse(client, accountant, entry_id)
    assert error_code(response) == (409, "finance.has_source")


async def test_takes_the_day_it_is_given(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    books = ledger.books
    entry_id = await books.posted(ledger.journal_id, ledger.sale())
    early = await _reverse(client, accountant, entry_id, reversal_date="2027-03-09")
    assert field_errors(early) == {("reversal_date", "out_of_range")}
    late = await _reverse(client, accountant, entry_id, reversal_date="2028-01-01")
    assert error_code(late) == (409, "finance.no_period")
    await books.lock(date(2027, 4, 1))
    locked = await _reverse(client, accountant, entry_id, reversal_date="2027-04-01")
    assert error_code(locked) == (409, "period_locked")
    assert (await books.entry(entry_id)).status == "posted"
    reversal = (await _reverse(client, accountant, entry_id, reversal_date="2027-05-01")).json()
    assert reversal["entry_date"] == "2027-05-01"
    stored = await books.entry(uuid.UUID(reversal["id"]))
    assert stored.accounting_period_id == await books.period_id(date(2027, 5, 1))

    other_id = await books.posted(ledger.journal_id, ledger.sale())
    same_day = await _reverse(client, accountant, other_id, reversal_date=DAY.isoformat())
    assert same_day.json()["entry_date"] == DAY.isoformat()


@pytest.mark.parametrize("zone", ["Pacific/Kiritimati", "Pacific/Pago_Pago"])
async def test_keeps_the_originals_date_until_its_period_is_locked(
    client: Client, accountant: Caller, ledger: Ledger, zone: str
) -> None:
    """And then lands on today, where the organization is: these two places never share a date."""
    books = ledger.books
    await books.change(Organization, books.organization_id, timezone=zone)
    today = datetime.now(UTC).astimezone(ZoneInfo(zone)).date()
    entry_date = date(today.year - 1, 12, 15)
    for start_year in {today.year - 1, today.year} - {DAY.year}:
        await books.year(start_year)
    first, second = [
        await books.posted(ledger.journal_id, ledger.sale(), entry_date=entry_date)
        for _ in range(2)
    ]
    reversal = (await _reverse(client, accountant, first)).json()
    assert reversal["entry_date"] == entry_date.isoformat()
    await books.lock(entry_date)
    reversal = (await _reverse(client, accountant, second)).json()
    assert reversal["entry_date"] == today.isoformat()


async def test_never_lands_before_the_original(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """An entry can be dated ahead. With its period locked, today is too early."""
    entry_date = date(datetime.now(UTC).year + 5, 6, 15)
    books = ledger.books
    await books.year(entry_date.year)
    await books.year(entry_date.year - 5) if entry_date.year - 5 != DAY.year else None
    entry_id = await books.posted(ledger.journal_id, ledger.sale(), entry_date=entry_date)
    await books.lock(entry_date)
    response = await _reverse(client, accountant, entry_id)
    assert error_code(response) == (409, "period_locked")


async def test_a_mistake_stays_correctable(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """Also after its account and its journal went out of use."""
    books = ledger.books
    account_id = await books.account(AccountType.ASSET)
    journal_id = await books.journal(is_default=False, code="OLD")
    entry_id = await books.posted(
        journal_id, [Line(account_id, "5.00"), Line(ledger.capital_id, "-5.00")]
    )
    await books.change(Account, account_id, status="inactive")
    await books.change(Journal, journal_id, status="inactive")
    reversal = (await _reverse(client, accountant, entry_id)).json()
    assert reversal["number"] == "OLD-2027-00002"


async def test_a_reason_is_needed(client: Client, accountant: Caller, ledger: Ledger) -> None:
    entry_id = await ledger.books.posted(ledger.journal_id, ledger.sale())
    response = await _reverse(client, accountant, entry_id, reason=" ")
    assert field_errors(response) == {("reason", "too_short")}
