"""Fiscal years, their twelve periods, and locking them (ACCOUNTING_RULES §10)."""

import uuid
from datetime import date, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select

from app.modules.finance.enums import PeriodStatus
from app.modules.finance.services.fiscal_years import month_starts
from app.modules.finance.tests.support import DAY, PERIODS, YEARS, Books, Ledger
from app.modules.organizations.interface import Organization
from app.shared.models.audit import AuditEvent
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

type Client = httpx.AsyncClient


async def _create(client: Client, caller: Caller, start_year: int = 2027) -> httpx.Response:
    return await client.post(YEARS, headers=caller.headers, json={"start_year": start_year})


async def _switch(
    client: Client, caller: Caller, period_id: uuid.UUID, action: str, version: int
) -> httpx.Response:
    url = f"{PERIODS}/{period_id}/actions/{action}"
    return await client.post(url, headers=caller.headers, json={"version": version})


@pytest.mark.parametrize("start_month", range(1, 13))
def test_twelve_months_follow_each_other(start_month: int) -> None:
    starts = month_starts(2027, start_month)
    assert len(starts) == 13
    assert (starts[0], starts[-1]) == (
        date(2027, start_month, 1),
        date(2028, start_month, 1),
    )
    assert all(each.day == 1 for each in starts)
    assert sorted(set(starts)) == starts


async def test_creates_a_year_with_its_twelve_open_periods(
    client: Client, accountant: Caller
) -> None:
    response = await _create(client, accountant, 2028)
    assert response.status_code == 201, response.text
    year = response.json()
    assert response.headers["Location"].endswith(f"{YEARS}/{year['id']}")
    assert (year["name"], year["start_date"], year["end_date"]) == (
        "FY2028",
        "2028-01-01",
        "2028-12-31",
    )
    periods = year["periods"]
    assert [period["period_no"] for period in periods] == list(range(1, 13))
    assert (periods[1]["start_date"], periods[1]["end_date"]) == ("2028-02-01", "2028-02-29")
    assert {period["status"] for period in periods} == {"open"}
    assert (await client.get(f"{YEARS}/{year['id']}", headers=accountant.headers)).json() == year


async def test_a_year_starts_in_the_organizations_month(
    client: Client, accountant: Caller, books: Books
) -> None:
    await books.change(Organization, books.organization_id, fiscal_year_start_month=7)
    year = (await _create(client, accountant)).json()
    assert (year["name"], year["start_date"], year["end_date"]) == (
        "FY2027",
        "2027-07-01",
        "2028-06-30",
    )
    assert year["periods"][-1]["start_date"] == "2028-06-01"


async def test_years_never_overlap(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    await elsewhere.year(2029)
    await books.year(2027)
    again = await _create(client, accountant)
    assert error_code(again) == (409, "finance.fiscal_year_overlaps")
    for neighbour in (2026, 2028, 2029):
        assert (await _create(client, accountant, neighbour)).status_code == 201


async def test_a_year_that_would_overlap_after_the_start_month_changed(
    client: Client, accountant: Caller, books: Books
) -> None:
    """The year from July 2026 reaches into the first half of the calendar year 2027."""
    await books.year(2026, start_month=7)
    assert error_code(await _create(client, accountant, 2027)) == (
        409,
        "finance.fiscal_year_overlaps",
    )
    assert (await _create(client, accountant, 2028)).status_code == 201


@pytest.mark.parametrize("start_year", [1999, 2101])
async def test_a_year_is_a_plausible_one(
    client: Client, accountant: Caller, start_year: int
) -> None:
    response = await _create(client, accountant, start_year)
    assert field_errors(response) == {("start_year", "out_of_range")}


async def test_lists_the_latest_first_and_finds_the_year_of_a_date(
    client: Client, accountant: Caller, books: Books
) -> None:
    for start_year in (2026, 2028, 2027):
        await books.year(start_year)

    async def names(**params: str) -> list[str]:
        response = await client.get(YEARS, headers=accountant.headers, params=params)
        assert all(len(item["periods"]) == 12 for item in response.json()["items"])
        return [item["name"] for item in response.json()["items"]]

    assert await names() == ["FY2028", "FY2027", "FY2026"]
    on = {"start_date__lte": "2027-03-10", "end_date__gte": "2027-03-10"}
    assert await names(**on) == ["FY2027"]


async def test_locks_and_unlocks_a_period(client: Client, accountant: Caller, books: Books) -> None:
    year_id = await books.year()
    period_id = await books.period_id()
    locked = await _switch(client, accountant, period_id, "lock", 1)
    assert locked.status_code == 200, locked.text
    body = locked.json()
    assert (body["status"], body["version"]) == ("locked", 2)
    assert body["locked_at"] is not None
    assert body["locked_by"]["id"] == str(accountant.user_id)
    year = (await client.get(f"{YEARS}/{year_id}", headers=accountant.headers)).json()
    assert [period["status"] for period in year["periods"]].count("locked") == 1
    assert year["periods"][2] == body

    again = await _switch(client, accountant, period_id, "lock", 2)
    assert error_code(again) == (409, "invalid_state_transition")
    stale = await _switch(client, accountant, period_id, "unlock", 1)
    assert error_code(stale) == (409, "version_conflict")
    unlocked = (await _switch(client, accountant, period_id, "unlock", 2)).json()
    assert (unlocked["status"], unlocked["locked_at"], unlocked["locked_by"]) == (
        "open",
        None,
        None,
    )
    again = await _switch(client, accountant, period_id, "unlock", 3)
    assert error_code(again) == (409, "invalid_state_transition")


async def test_locking_is_in_the_audit_trail_by_name(
    client: Client, accountant: Caller, books: Books
) -> None:
    await books.year()
    period_id = await books.period_id()
    await _switch(client, accountant, period_id, "lock", 1)
    await _switch(client, accountant, period_id, "unlock", 2)
    actions = await audited_actions(books.session, "finance.accounting_period", period_id)
    assert [each for each in actions if each.endswith("locked")] == [
        "finance.accounting_period.locked",
        "finance.accounting_period.unlocked",
    ]
    statement = select(AuditEvent.details).where(
        AuditEvent.entity_id == period_id, AuditEvent.action == "finance.accounting_period.locked"
    )
    details = (await books.session.execute(statement)).scalar_one()
    assert details == {"start_date": DAY.replace(day=1).isoformat()}


async def test_a_closed_period_stays_closed(
    client: Client, accountant: Caller, books: Books
) -> None:
    """The year-end close (Phase 7) is for good."""
    await books.year()
    await books.lock(status=PeriodStatus.CLOSED)
    period_id = await books.period_id()
    for action in ("lock", "unlock"):
        response = await _switch(client, accountant, period_id, action, 2)
        assert error_code(response) == (409, "invalid_state_transition")


async def test_deletes_a_year_that_nothing_happened_in(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    books = ledger.books

    async def delete(year_id: uuid.UUID) -> Any:
        return await client.delete(f"{YEARS}/{year_id}", headers=accountant.headers)

    unused = await books.year(2028)
    assert (await delete(unused)).status_code == 204
    assert error_code(await delete(unused)) == (404, "not_found")

    locked = await books.year(2029)
    await books.lock(date(2029, 12, 31))
    assert error_code(await delete(locked)) == (409, "period_locked")

    await books.posted(ledger.journal_id, ledger.sale())
    response = await client.get(YEARS, headers=accountant.headers)
    [used] = [item["id"] for item in response.json()["items"] if item["name"] == "FY2027"]
    assert error_code(await delete(used)) == (409, "record_in_use")


async def test_drafts_do_not_keep_a_year(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """A draft belongs to no period: posting it looks for one by its date."""
    year_id = await ledger.books.year(2028)
    entry_date = DAY + timedelta(days=366)
    await ledger.books.draft(ledger.journal_id, ledger.sale(), entry_date=entry_date)
    response = await client.delete(f"{YEARS}/{year_id}", headers=accountant.headers)
    assert response.status_code == 204
