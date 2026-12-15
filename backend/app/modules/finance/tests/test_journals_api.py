"""Journals: each type's default, and the code that its entries are numbered with."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.finance.tests.support import JOURNALS, Books, Ledger
from app.shared.services.postings import JournalType
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

type Client = httpx.AsyncClient


async def _create(client: Client, caller: Caller, **values: Any) -> httpx.Response:
    body = {"code": "GEN", "name_en": "Synthetic", "journal_type": "general"} | values
    return await client.post(JOURNALS, headers=caller.headers, json=body)


async def _read(client: Client, caller: Caller, journal_id: uuid.UUID) -> dict[str, Any]:
    body: dict[str, Any] = (
        await client.get(f"{JOURNALS}/{journal_id}", headers=caller.headers)
    ).json()
    return body


async def _action(
    client: Client, caller: Caller, journal_id: uuid.UUID, action: str
) -> httpx.Response:
    version = (await _read(client, caller, journal_id))["version"]
    url = f"{JOURNALS}/{journal_id}/actions/{action}"
    return await client.post(url, headers=caller.headers, json={"version": version})


async def test_the_first_journal_of_a_type_is_its_default(
    client: Client, accountant: Caller, elsewhere: Books
) -> None:
    await elsewhere.journal()
    first = await _create(client, accountant, code="gen")
    assert first.status_code == 201, first.text
    assert first.headers["Location"].endswith(f"{JOURNALS}/{first.json()['id']}")
    assert (first.json()["code"], first.json()["is_default"]) == ("GEN", True)
    second = (await _create(client, accountant, code="ADJ")).json()
    assert (second["is_default"], second["status"], second["version"]) == (False, "active", 1)
    bank = (await _create(client, accountant, code="BNK", journal_type="bank")).json()
    assert bank["is_default"] is True


async def test_refuses_a_journal_that_makes_no_sense(client: Client, accountant: Caller) -> None:
    assert field_errors(await _create(client, accountant, name_en=None)) == {
        ("name_en", "required"),
        ("name_ar", "required"),
    }
    unknown = await _create(client, accountant, journal_type="secret")
    assert field_errors(unknown) == {("journal_type", "invalid_choice")}
    given = await _create(client, accountant, is_default=True)
    assert field_errors(given) == {("is_default", "unknown_field")}
    await _create(client, accountant)
    again = await _create(client, accountant, journal_type="bank")
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("code", "not_unique")}


async def test_makes_another_one_the_default(
    client: Client, accountant: Caller, books: Books
) -> None:
    former = await books.journal()
    other = await books.journal(is_default=False)
    bank = await books.journal(JournalType.BANK)
    response = await _action(client, accountant, other, "make-default")
    assert response.status_code == 200, response.text
    defaults = {
        each: (await _read(client, accountant, each))["is_default"]
        for each in (former, other, bank)
    }
    assert defaults == {former: False, other: True, bank: True}
    again = await _action(client, accountant, other, "make-default")
    assert error_code(again) == (409, "invalid_state_transition")


async def test_only_an_active_journal_becomes_the_default(
    client: Client, accountant: Caller, books: Books
) -> None:
    await books.journal()
    inactive = await books.journal(is_default=False, status="inactive")
    refused = await _action(client, accountant, inactive, "make-default")
    assert error_code(refused) == (409, "invalid_state_transition")
    assert (await _action(client, accountant, inactive, "activate")).json()["status"] == "active"
    assert (await _action(client, accountant, inactive, "make-default")).status_code == 200


async def test_a_default_journal_stays(client: Client, accountant: Caller, books: Books) -> None:
    default = await books.journal()
    off = await _action(client, accountant, default, "deactivate")
    gone = await client.delete(f"{JOURNALS}/{default}", headers=accountant.headers)
    for response in (off, gone):
        assert error_code(response) == (409, "finance.default_journal")
    other = await books.journal(is_default=False)
    assert (await _action(client, accountant, other, "deactivate")).json()["status"] == "inactive"
    assert (
        await client.delete(f"{JOURNALS}/{other}", headers=accountant.headers)
    ).status_code == 204


@pytest.mark.parametrize("posted", [False, True])
async def test_the_code_is_fixed_once_an_entry_is_numbered_with_it(
    client: Client, accountant: Caller, ledger: Ledger, posted: bool
) -> None:
    make = ledger.books.posted if posted else ledger.books.draft
    await make(ledger.journal_id, ledger.sale())
    url = f"{JOURNALS}/{ledger.journal_id}"
    renamed = await client.patch(
        url, headers=accountant.headers, json={"version": 1, "code": "GEN", "name_ar": "اليومية"}
    )
    assert renamed.json()["name_ar"] == "اليومية"
    recoded = await client.patch(url, headers=accountant.headers, json={"version": 2, "code": "GJ"})
    if posted:
        assert error_code(recoded) == (409, "finance.journal_code_fixed")
    else:
        assert recoded.json()["code"] == "GJ"


async def test_changes_need_the_version_and_a_name(
    client: Client, accountant: Caller, books: Books
) -> None:
    url = f"{JOURNALS}/{await books.journal()}"
    stale = {"version": 3, "name_en": "Late"}
    response = await client.patch(url, headers=accountant.headers, json=stale)
    assert error_code(response) == (409, "version_conflict")
    nameless = {"version": 1, "name_en": None}
    response = await client.patch(url, headers=accountant.headers, json=nameless)
    assert ("name_en", "required") in field_errors(response)
    fixed = {"version": 1, "journal_type": "bank"}
    response = await client.patch(url, headers=accountant.headers, json=fixed)
    assert field_errors(response) == {("journal_type", "unknown_field")}


async def test_a_journal_with_entries_is_kept(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    used = await ledger.books.journal(is_default=False)
    await ledger.books.draft(used, ledger.sale())
    response = await client.delete(f"{JOURNALS}/{used}", headers=accountant.headers)
    assert error_code(response) == (409, "record_in_use")


async def test_lists_by_type_and_default(client: Client, accountant: Caller, books: Books) -> None:
    await books.journal(code="B", name_ar="العامة")
    await books.journal(code="A", is_default=False, status="inactive")
    await books.journal(JournalType.BANK, code="C")

    async def codes(**params: Any) -> list[str]:
        response = await client.get(JOURNALS, headers=accountant.headers, params=params)
        return [item["code"] for item in response.json()["items"]]

    assert await codes() == ["A", "B", "C"]
    assert await codes(journal_type="bank") == ["C"]
    assert await codes(is_default="true") == ["B", "C"]
    assert await codes(status="inactive") == ["A"]
    assert await codes(q="العامه") == ["B"]
