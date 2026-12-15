"""The chart of accounts: the tree, what each account may be, and what using one fixes."""

import uuid
from typing import Any

import httpx
import pytest

from app.modules.finance.enums import AccountType
from app.modules.finance.models import Account
from app.modules.finance.tests.support import ACCOUNTS, Books, Ledger, Line
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

type Client = httpx.AsyncClient


def _body(**values: Any) -> dict[str, Any]:
    defaults = {"code": "1100", "name_en": "Synthetic", "account_type": "asset", "subtype": "bank"}
    return {
        name: str(value) if isinstance(value, uuid.UUID) else value
        for name, value in (defaults | values).items()
    }


async def _patch(
    client: Client, caller: Caller, account_id: uuid.UUID, **changes: Any
) -> httpx.Response:
    url = f"{ACCOUNTS}/{account_id}"
    current = (await client.get(url, headers=caller.headers)).json()
    changes = {name: str(v) if isinstance(v, uuid.UUID) else v for name, v in changes.items()}
    return await client.patch(
        url, headers=caller.headers, json={"version": current["version"]} | changes
    )


async def _action(
    client: Client, caller: Caller, account_id: uuid.UUID, action: str
) -> httpx.Response:
    url = f"{ACCOUNTS}/{account_id}"
    current = (await client.get(url, headers=caller.headers)).json()
    return await client.post(
        f"{url}/actions/{action}", headers=caller.headers, json={"version": current["version"]}
    )


async def test_creates_a_heading_with_an_account_under_it(
    client: Client, accountant: Caller, books: Books
) -> None:
    heading = _body(code="11", name_ar="النقدية", is_postable=False, subtype=None)
    top = await client.post(ACCOUNTS, headers=accountant.headers, json=heading)
    assert top.status_code == 201, top.text
    top_id = uuid.UUID(top.json()["id"])
    assert top.headers["Location"].endswith(f"{ACCOUNTS}/{top_id}")

    body = _body(code="11-a", parent_id=top_id, currency_code="USD")
    account = (await client.post(ACCOUNTS, headers=accountant.headers, json=body)).json()
    assert account["parent"] == {
        "id": str(top_id),
        "code": "11",
        "name_en": "Synthetic",
        "name_ar": "النقدية",
    }
    facts = {name: account[name] for name in ("code", "subtype", "is_postable", "currency_code")}
    assert facts == {"code": "11-A", "subtype": "bank", "is_postable": True, "currency_code": "USD"}
    stored = await books.session.get_one(Account, uuid.UUID(account["id"]))
    assert stored.path == f"/{top_id}/{stored.id}/"


@pytest.mark.parametrize(
    ("values", "problem"),
    [
        ({"name_en": None}, ("name_en", "required")),
        ({"subtype": None}, ("subtype", "required")),
        ({"subtype": "payable"}, ("subtype", "invalid_choice")),
        ({"subtype": "payable", "is_postable": False}, ("subtype", "invalid_choice")),
        ({"account_type": "other"}, ("account_type", "invalid_choice")),
        ({"currency_code": "XXX"}, ("currency_code", "invalid_reference")),
        ({"currency_code": "JPY"}, ("currency_code", "inactive_reference")),
        ({"parent_id": uuid.uuid7()}, ("parent_id", "invalid_reference")),
        ({"status": "inactive"}, ("status", "unknown_field")),
    ],
)
async def test_refuses_an_account_that_makes_no_sense(
    client: Client, accountant: Caller, values: dict[str, Any], problem: tuple[str, str]
) -> None:
    response = await client.post(ACCOUNTS, headers=accountant.headers, json=_body(**values))
    assert error_code(response) == (422, "validation_error")
    assert problem in field_errors(response)


async def test_an_account_belongs_under_an_active_heading_of_its_type(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    async def attempt(parent_id: uuid.UUID) -> set[tuple[str, str]]:
        body = _body(parent_id=parent_id)
        return field_errors(await client.post(ACCOUNTS, headers=accountant.headers, json=body))

    assert await attempt(await books.account()) == {("parent_id", "invalid_choice")}
    liabilities = await books.account(AccountType.LIABILITY, is_postable=False)
    assert await attempt(liabilities) == {("account_type", "invalid_choice")}
    closed = await books.account(is_postable=False, status="inactive")
    assert await attempt(closed) == {("parent_id", "inactive_reference")}
    theirs = await elsewhere.account(is_postable=False)
    assert await attempt(theirs) == {("parent_id", "invalid_reference")}


async def test_a_code_is_used_once_in_each_organization(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    await books.account(code="1100")
    await elsewhere.account(code="1200")
    taken = await client.post(ACCOUNTS, headers=accountant.headers, json=_body())
    assert error_code(taken) == (409, "duplicate_record")
    assert field_errors(taken) == {("code", "not_unique")}
    free = await client.post(ACCOUNTS, headers=accountant.headers, json=_body(code="1200"))
    assert free.status_code == 201


async def test_moves_a_heading_with_everything_under_it(
    client: Client, accountant: Caller, books: Books
) -> None:
    a = await books.account(is_postable=False)
    b = await books.account(is_postable=False, parent=a)
    c = await books.account(parent=b)
    d = await books.account(is_postable=False)

    response = await _patch(client, accountant, b, parent_id=d)
    assert response.status_code == 200, response.text
    assert response.json()["parent"]["id"] == str(d)
    paths = {
        each: (await books.session.get_one(Account, each, populate_existing=True)).path
        for each in (a, b, c)
    }
    assert paths == {a: f"/{a}/", b: f"/{d}/{b}/", c: f"/{d}/{b}/{c}/"}
    top = (await _patch(client, accountant, b, parent_id=None)).json()
    assert top["parent"] is None


async def test_an_account_never_goes_under_itself(
    client: Client, accountant: Caller, books: Books
) -> None:
    a = await books.account(is_postable=False)
    b = await books.account(is_postable=False, parent=a)
    for target in (a, b):
        response = await _patch(client, accountant, a, parent_id=target)
        assert error_code(response) == (422, "finance.hierarchy_cycle")


async def test_a_move_keeps_to_the_type(client: Client, accountant: Caller, books: Books) -> None:
    asset = await books.account()
    equity = await books.account(AccountType.EQUITY, is_postable=False)
    response = await _patch(client, accountant, asset, parent_id=equity)
    assert field_errors(response) == {("account_type", "invalid_choice")}


async def test_changes_what_it_is_called_and_its_kind(
    client: Client, accountant: Caller, books: Books
) -> None:
    account_id = await books.account(code="1100")
    response = await _patch(
        client, accountant, account_id, code="1101", name_en=None, name_ar="بنك", subtype="cash"
    )
    body = response.json()
    assert (body["code"], body["name_en"], body["name_ar"], body["subtype"]) == (
        "1101",
        None,
        "بنك",
        "cash",
    )
    assert body["version"] == 2
    nameless = await _patch(client, accountant, account_id, name_ar=None)
    assert ("name_ar", "required") in field_errors(nameless)
    wrong = await _patch(client, accountant, account_id, subtype="revenue")
    assert field_errors(wrong) == {("subtype", "invalid_choice")}
    for field in ("account_type", "status"):
        fixed = await _patch(client, accountant, account_id, **{field: "asset"})
        assert field_errors(fixed) == {(field, "unknown_field")}


async def test_a_stale_version_is_refused(client: Client, accountant: Caller, books: Books) -> None:
    url = f"{ACCOUNTS}/{await books.account()}"
    body = {"version": 7, "name_en": "Late"}
    response = await client.patch(url, headers=accountant.headers, json=body)
    assert error_code(response) == (409, "version_conflict")


async def test_a_heading_takes_entries_only_once_nothing_is_under_it(
    client: Client, accountant: Caller, books: Books
) -> None:
    heading = await books.account(is_postable=False)
    under = await books.account(parent=heading)
    refused = await _patch(client, accountant, heading, is_postable=True, subtype="bank")
    assert field_errors(refused) == {("is_postable", "invalid_choice")}
    assert "Accounts are under it" in refused.json()["error"]["details"][0]["message"]

    await _patch(client, accountant, under, parent_id=None)
    without = await _patch(client, accountant, heading, is_postable=True)
    assert field_errors(without) == {("subtype", "required")}
    response = await _patch(client, accountant, heading, is_postable=True, subtype="bank")
    assert response.json()["is_postable"] is True


async def test_using_an_account_fixes_its_currency_and_that_it_takes_entries(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    """A draft counts too: its lines are in the account already."""
    await ledger.books.draft(ledger.journal_id, [Line(ledger.bank_id, "5.00")])
    for changes in ({"currency_code": "USD"}, {"is_postable": False}):
        response = await _patch(client, accountant, ledger.bank_id, **changes)
        assert error_code(response) == (409, "finance.account_in_use")
    # The same values are no change, and a name can change at any time.
    same = {"currency_code": None, "is_postable": True, "name_en": "Renamed"}
    assert (await _patch(client, accountant, ledger.bank_id, **same)).status_code == 200
    unused = await _patch(client, accountant, ledger.expense_id, currency_code="USD")
    assert unused.json()["currency_code"] == "USD"


async def test_an_inactive_currency_is_refused_only_when_it_is_new(
    client: Client, accountant: Caller, books: Books
) -> None:
    account_id = await books.account(currency_code="JPY")
    kept = await _patch(client, accountant, account_id, currency_code="JPY", name_en="Renamed")
    assert kept.status_code == 200
    changed = await _patch(client, accountant, account_id, currency_code="AUD")
    assert field_errors(changed) == {("currency_code", "inactive_reference")}


async def test_deactivates_from_the_bottom_and_activates_from_the_top(
    client: Client, accountant: Caller, books: Books
) -> None:
    heading = await books.account(is_postable=False)
    under = await books.account(parent=heading)
    blocked = await _action(client, accountant, heading, "deactivate")
    assert error_code(blocked) == (409, "finance.active_dependents")
    for account_id in (under, heading):
        done = await _action(client, accountant, account_id, "deactivate")
        assert done.json()["status"] == "inactive"
    blocked = await _action(client, accountant, under, "activate")
    assert error_code(blocked) == (409, "finance.parent_inactive")
    for account_id in (heading, under):
        done = await _action(client, accountant, account_id, "activate")
        assert done.json()["status"] == "active"


async def test_an_account_that_a_role_stands_for_stays_usable(
    client: Client, accountant: Caller, books: Books
) -> None:
    account_id = await books.account()
    await books.role("bank", account_id)
    off = await _action(client, accountant, account_id, "deactivate")
    heading = await _patch(client, accountant, account_id, is_postable=False)
    for response in (off, heading):
        assert error_code(response) == (409, "finance.active_dependents")


async def test_deletes_only_an_account_that_nothing_refers_to(
    client: Client, accountant: Caller, ledger: Ledger
) -> None:
    books = ledger.books
    heading = await books.account(is_postable=False)
    under = await books.account(parent=heading)
    await books.role("cash", ledger.expense_id)
    await books.draft(ledger.journal_id, [Line(ledger.bank_id, "5.00")])
    for used in (heading, ledger.expense_id, ledger.bank_id):
        response = await client.delete(f"{ACCOUNTS}/{used}", headers=accountant.headers)
        assert error_code(response) == (409, "record_in_use"), used
    for free in (under, heading):
        response = await client.delete(f"{ACCOUNTS}/{free}", headers=accountant.headers)
        assert response.status_code == 204


async def test_lists_by_place_type_and_search(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    await elsewhere.account(code="0001")
    heading = await books.account(code="1", is_postable=False, name_ar="الأصول")
    await books.account(code="12", parent=heading, subtype="cash")
    await books.account(code="11", parent=heading, currency_code="USD")
    await books.account(AccountType.EXPENSE, code="5")

    async def codes(**params: Any) -> list[str]:
        response = await client.get(ACCOUNTS, headers=accountant.headers, params=params)
        assert response.status_code == 200, response.text
        return [item["code"] for item in response.json()["items"]]

    assert await codes() == ["1", "11", "12", "5"]
    assert await codes(parent_id__isnull="true") == ["1", "5"]
    assert await codes(parent_id=str(heading)) == ["11", "12"]
    assert await codes(account_type="expense") == ["5"]
    assert await codes(subtype="cash") == ["12"]
    assert await codes(is_postable="false") == ["1"]
    assert await codes(currency_code="USD") == ["11"]
    assert await codes(q="الاصول") == ["1"]
