"""Manual entries while they are drafts: who changes them, and what their lines may say."""

import uuid
from typing import Any

import httpx
import pytest
from sqlalchemy import func, select

from app.modules.finance.models import JournalLine
from app.modules.finance.permissions import ENTRIES_CREATE, ENTRIES_VIEW
from app.modules.finance.tests.support import DAY, ENTRIES, Books, Ledger, Line
from app.shared.models.audit import AuditEvent
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

type Client = httpx.AsyncClient


def _body(ledger: Ledger, *lines: Line, **values: Any) -> dict[str, Any]:
    body = {
        "journal_id": str(ledger.journal_id),
        "entry_date": DAY.isoformat(),
        "description": "Synthetic rent",
        "lines": [line.written() for line in lines or ledger.sale()],
    }
    return body | values


async def _create(
    client: Client, caller: Caller, ledger: Ledger, *lines: Line, **values: Any
) -> httpx.Response:
    return await client.post(ENTRIES, headers=caller.headers, json=_body(ledger, *lines, **values))


async def test_prepares_a_draft(client: Client, accountant: Caller, ledger: Ledger) -> None:
    details = {
        "cost_center_id": ledger.books.records.cost_center_id,
        "analytic_account_id": await ledger.books.analytic_account(code="P-1"),
        "finance_partner_id": await ledger.books.partner(),
        "description": "March",
    }
    lines = [
        Line(ledger.expense_id, "1250.50", details=details),
        Line(ledger.bank_id, "-25.00", "USD"),
    ]
    response = await _create(client, accountant, ledger, *lines)
    assert response.status_code == 201, response.text
    entry = response.json()
    assert response.headers["Location"].endswith(f"{ENTRIES}/{entry['id']}")
    facts = {name: entry[name] for name in ("number", "status", "posting_kind", "total", "version")}
    assert facts == {
        "number": None,
        "status": "draft",
        "posting_kind": "manual",
        "total": None,
        "version": 1,
    }
    assert entry["journal"]["code"] == "GEN"
    assert (entry["base_currency_code"], entry["can_update"]) == ("EGP", True)
    assert entry["prepared_by"]["id"] == str(accountant.user_id)
    debit, credit = entry["lines"]
    assert (debit["line_no"], debit["debit"], debit["credit"]) == (1, "1250.5000", None)
    assert (credit["line_no"], credit["debit"], credit["credit"]) == (2, None, "25.0000")
    assert debit["account"]["id"] == str(ledger.expense_id)
    assert debit["cost_center"]["id"] == str(details["cost_center_id"])
    assert debit["analytic_account"]["code"] == "P-1"
    assert debit["finance_partner"]["partner_kind"] == "customer"
    assert debit["description"] == "March"
    assert {credit[name] for name in ("cost_center", "analytic_account", "finance_partner")} == {
        None
    }
    for line in entry["lines"]:
        assert {line[name] for name in ("exchange_rate", "base_debit", "base_credit")} == {None}
    assert entry["totals"] == [
        {"currency_code": "EGP", "debit": "1250.5000", "credit": "0"},
        {"currency_code": "USD", "debit": "0", "credit": "25.0000"},
    ]


@pytest.mark.parametrize(
    ("values", "problem"),
    [
        ({"lines": []}, ("lines", "too_short")),
        ({"description": "  "}, ("description", "too_short")),
        ({"description": None}, ("description", "invalid_format")),
        ({"entry_date": "2027-02-30"}, ("entry_date", "invalid_format")),
        ({"journal_id": str(uuid.uuid7())}, ("journal_id", "invalid_reference")),
        ({"posting_kind": "payroll"}, ("posting_kind", "unknown_field")),
        ({"number": "GEN-1"}, ("number", "unknown_field")),
    ],
)
async def test_refuses_a_draft_that_makes_no_sense(
    client: Client,
    accountant: Caller,
    ledger: Ledger,
    values: dict[str, Any],
    problem: tuple[str, str],
) -> None:
    response = await _create(client, accountant, ledger, **values)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {problem}


@pytest.mark.parametrize(
    ("line", "problem"),
    [
        ({}, ("lines.0.debit", "required")),
        ({"debit": "1", "credit": "1"}, ("lines.0.credit", "invalid_choice")),
        ({"debit": "0"}, ("lines.0.debit", "out_of_range")),
        ({"credit": "-1"}, ("lines.0.credit", "out_of_range")),
        ({"debit": 1.5}, ("lines.0.debit", "invalid_format")),
        ({"debit": "1.00001"}, ("lines.0.debit", "out_of_range")),
        ({"debit": "1.005"}, ("lines.0.debit", "out_of_range")),
        ({"credit": "1.005"}, ("lines.0.credit", "out_of_range")),
        ({"debit": "1", "currency_code": "JPY"}, ("lines.0.currency_code", "inactive_reference")),
        ({"debit": "1", "currency_code": "XXX"}, ("lines.0.currency_code", "invalid_reference")),
        ({"debit": "1", "amount": "1"}, ("lines.0.amount", "unknown_field")),
        *(
            ({"debit": "1", name: str(uuid.uuid7())}, (f"lines.0.{name}", "invalid_reference"))
            for name in ("cost_center_id", "analytic_account_id", "finance_partner_id")
        ),
    ],
)
async def test_refuses_a_line_that_makes_no_sense(
    client: Client,
    accountant: Caller,
    ledger: Ledger,
    line: dict[str, Any],
    problem: tuple[str, str],
) -> None:
    written = {"account_id": str(ledger.bank_id), "currency_code": "EGP"} | line
    response = await _create(client, accountant, ledger, lines=[written])
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {problem}


async def test_a_line_uses_an_account_that_takes_it(
    client: Client, accountant: Caller, ledger: Ledger, elsewhere: Books
) -> None:
    books = ledger.books
    lines = [
        Line(await books.account(is_postable=False), "1.00"),
        Line(await books.account(status="inactive"), "1.00"),
        Line(await books.account(currency_code="USD"), "1.00"),
        Line(await books.account(currency_code="USD"), "1.00", "USD"),
        Line(await elsewhere.account(), "1.00"),
    ]
    response = await _create(client, accountant, ledger, *lines)
    assert field_errors(response) == {
        ("lines.0.account_id", "invalid_choice"),
        ("lines.1.account_id", "inactive_reference"),
        ("lines.2.currency_code", "invalid_choice"),
        ("lines.4.account_id", "invalid_reference"),
    }
    messages = [detail["message"] for detail in response.json()["error"]["details"]]
    assert "This account takes only USD." in messages


async def test_the_decimals_depend_on_the_currency(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """An Omani rial has 1000 baisa."""
    fine = await _create(client, accountant, ledger, Line(ledger.bank_id, "1.005", "OMR"))
    assert fine.status_code == 201, fine.text
    response = await _create(client, accountant, ledger, Line(ledger.bank_id, "1.0005", "OMR"))
    assert field_errors(response) == {("lines.0.debit", "out_of_range")}
    [detail] = response.json()["error"]["details"]
    assert detail["message"] == "This currency has at most 3 decimal places."


async def test_an_inactive_journal_takes_no_new_drafts(
    client: Client, accountant: Caller, ledger: Ledger, elsewhere: Books
) -> None:
    books = ledger.books
    inactive = await books.journal(is_default=False, status="inactive")
    theirs = await elsewhere.journal()
    for journal_id, code in ((inactive, "inactive_reference"), (theirs, "invalid_reference")):
        response = await _create(client, accountant, ledger, journal_id=str(journal_id))
        assert field_errors(response) == {("journal_id", code)}
    draft = await books.draft(ledger.journal_id, ledger.sale(), prepared_by=accountant.user_id)
    moved = await client.patch(
        f"{ENTRIES}/{draft}",
        headers=accountant.headers,
        json={"version": 1, "journal_id": str(inactive)},
    )
    assert field_errors(moved) == {("journal_id", "inactive_reference")}


async def test_replaces_the_lines_and_keeps_the_rest(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    entry = (await _create(client, accountant, ledger)).json()
    url = f"{ENTRIES}/{entry['id']}"
    lines = [Line(ledger.expense_id, "7.00").written()]
    changed = await client.patch(
        url, headers=accountant.headers, json={"version": 1, "lines": lines}
    )
    assert changed.status_code == 200, changed.text
    body = changed.json()
    assert (body["description"], body["version"]) == ("Synthetic rent", 2)
    assert [(line["line_no"], line["debit"]) for line in body["lines"]] == [(1, "7.0000")]

    described = {"version": 2, "description": "Other", "entry_date": "2027-04-01"}
    body = (await client.patch(url, headers=accountant.headers, json=described)).json()
    assert (body["description"], body["entry_date"], len(body["lines"])) == (
        "Other",
        "2027-04-01",
        1,
    )
    stale = await client.patch(url, headers=accountant.headers, json=described)
    assert error_code(stale) == (409, "version_conflict")


async def test_the_audit_trail_keeps_what_the_lines_said(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    entry = (await _create(client, accountant, ledger)).json()
    lines = [Line(ledger.expense_id, "7.00").written()]
    await client.patch(
        f"{ENTRIES}/{entry['id']}",
        headers=accountant.headers,
        json={"version": 1, "lines": lines},
    )
    statement = (
        select(AuditEvent.details)
        .where(AuditEvent.action == "finance.journal_entry.lines_written")
        .where(AuditEvent.entity_id == uuid.UUID(entry["id"]))
        .order_by(AuditEvent.chain_seq)
    )
    first, second = (await ledger.books.session.execute(statement)).scalars()
    assert first is not None
    assert [line["amount"] for line in first["lines"]] == ["100.00", "-100.00"]
    assert second == {
        "lines": [{"account_id": str(ledger.expense_id), "amount": "7.00", "currency": "EGP"}]
    }


async def test_only_whoever_prepared_a_draft_changes_it(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """Otherwise somebody could put their own figures into it, and post them (SoD-02)."""
    entry = (await _create(client, accountant, ledger)).json()
    colleague = ledger.books.caller(ENTRIES_CREATE, ENTRIES_VIEW)
    url = f"{ENTRIES}/{entry['id']}"
    assert (await client.get(url, headers=colleague.headers)).json()["can_update"] is False
    body = {"version": 1, "description": "Mine now"}
    refused = await client.patch(url, headers=colleague.headers, json=body)
    assert error_code(refused) == (403, "permission_denied")
    assert (await client.delete(url, headers=colleague.headers)).status_code == 204


async def test_a_posted_entry_is_neither_changed_nor_deleted(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """I-4. The database refuses it too: `test_ledger_guards.py`."""
    entry_id = await ledger.books.posted(
        ledger.journal_id, ledger.sale(), prepared_by=accountant.user_id
    )
    url = f"{ENTRIES}/{entry_id}"
    body = {"version": 2, "description": "Changed"}
    changed = await client.patch(url, headers=accountant.headers, json=body)
    deleted = await client.delete(url, headers=accountant.headers)
    for response in (changed, deleted):
        assert error_code(response) == (409, "invalid_state_transition")
    assert (await client.get(url, headers=accountant.headers)).json()["can_update"] is False


async def test_deleting_a_draft_takes_its_lines(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    entry = (await _create(client, accountant, ledger)).json()
    url = f"{ENTRIES}/{entry['id']}"
    assert (await client.delete(url, headers=accountant.headers)).status_code == 204
    assert error_code(await client.get(url, headers=accountant.headers)) == (404, "not_found")
    statement = select(func.count()).where(JournalLine.journal_entry_id == uuid.UUID(entry["id"]))
    assert (await ledger.books.session.execute(statement)).scalar_one() == 0


async def test_lists_the_latest_first_and_filters(
    client: Client, accountant: Caller, ledger: Ledger, elsewhere: Books
) -> None:
    books = ledger.books
    await elsewhere.draft(await elsewhere.journal(), [Line(await elsewhere.account(), "1")])
    source: dict[str, Any] = {
        "source_type": "crm.deal",
        "source_id": uuid.uuid7(),
        "posting_kind": "test_sale",
    }
    for description, day, values in (("Old", 1, {}), ("New", 20, {}), ("Deal", 10, source)):
        entry_date = DAY.replace(day=day)
        await books.draft(
            ledger.journal_id,
            ledger.sale(),
            description=description,
            entry_date=entry_date,
            **values,
        )
    await books.posted(ledger.journal_id, ledger.sale(), description="إيجار المكتب")

    async def names(**params: Any) -> list[str]:
        response = await client.get(ENTRIES, headers=accountant.headers, params=params)
        assert response.status_code == 200, response.text
        return [item["description"] for item in response.json()["items"]]

    posted = "إيجار المكتب"
    assert await names() == ["New", posted, "Deal", "Old"]
    assert await names(status="posted") == [posted]
    assert await names(entry_date__gte="2027-03-11") == ["New"]
    assert await names(posting_kind="test_sale") == ["Deal"]
    assert await names(source_id__isnull="true", sort="entry_date") == ["Old", posted, "New"]
    assert await names(q="ايجار") == [posted]
    assert await names(q="GEN-2027") == [posted]
    assert await names(journal_id=str(await books.journal(is_default=False))) == []
