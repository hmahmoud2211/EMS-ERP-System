"""Which account each role stands for (ACCOUNTING_RULES §2)."""

import uuid
from pathlib import Path

import httpx
import pytest

from app.modules.finance.enums import AccountRole, AccountType
from app.modules.finance.models import AccountRoleMapping
from app.modules.finance.roles import ROLE_TYPES
from app.modules.finance.tests.support import ROLES, Books
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.audit import audited_actions

type Client = httpx.AsyncClient
RULES = Path(__file__).parents[5] / "docs" / "ACCOUNTING_RULES.md"


async def _put(client: Client, caller: Caller, role: str, account_id: uuid.UUID) -> httpx.Response:
    body = {"account_id": str(account_id)}
    return await client.put(f"{ROLES}/{role}", headers=caller.headers, json=body)


def test_the_roles_are_those_of_the_accounting_rules() -> None:
    assert set(ROLE_TYPES) == set(AccountRole)
    table = RULES.read_text().partition("### Required control accounts")[2].partition("## 3.")[0]
    documented = {
        name.strip("`")
        for line in table.splitlines()
        if line.startswith("| `")
        for name in line.split("|")[1].replace("/", ",").replace(" ", "").split(",")
    }
    assert documented == {role.value for role in AccountRole}


async def test_lists_every_role_with_its_account_or_none(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    account_id = await books.account(code="1100")
    await books.role("bank", account_id)
    await elsewhere.role("cash", await elsewhere.account())
    items = (await client.get(ROLES, headers=accountant.headers)).json()
    assert [item["role"] for item in items] == [role.value for role in AccountRole]
    mapped = {item["role"]: item["account"] for item in items if item["account"]}
    assert mapped.keys() == {"bank"}
    assert (mapped["bank"]["id"], mapped["bank"]["code"]) == (str(account_id), "1100")
    types = {item["role"]: item["account_types"] for item in items}
    assert (types["payable"], types["fx_gain"]) == (["liability"], ["income", "expense"])


async def test_replaces_the_account_of_a_role(
    client: Client, accountant: Caller, books: Books
) -> None:
    first, second = await books.account(), await books.account()
    for account_id in (first, second):
        response = await _put(client, accountant, "bank", account_id)
        assert response.status_code == 200, response.text
        assert response.json()["account"]["id"] == str(account_id)
    rows = await books.session.execute(AccountRoleMapping.__table__.select())
    [row] = rows.all()
    actions = await audited_actions(books.session, "finance.account_role", row.id)
    assert actions == ["finance.account_role.created", "finance.account_role.updated"]


async def test_one_account_may_stand_for_several_roles(
    client: Client, accountant: Caller, books: Books
) -> None:
    result = await books.account(AccountType.EXPENSE)
    for role in ("fx_gain", "fx_loss", "rounding"):
        assert (await _put(client, accountant, role, result)).status_code == 200


async def test_refuses_an_account_that_could_not_take_the_postings(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    cases = {
        await books.account(AccountType.EQUITY): "invalid_choice",
        await books.account(is_postable=False): "invalid_choice",
        await books.account(status="inactive"): "inactive_reference",
        await elsewhere.account(): "invalid_reference",
    }
    for account_id, code in cases.items():
        response = await _put(client, accountant, "bank", account_id)
        assert field_errors(response) == {("account_id", code)}
    unknown = await _put(client, accountant, "petty_crime", await books.account())
    assert unknown.status_code in {400, 422}


async def test_clears_a_role_once(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    await elsewhere.role("bank", await elsewhere.account())
    await books.role("bank", await books.account())
    url = f"{ROLES}/bank"
    assert (await client.delete(url, headers=accountant.headers)).status_code == 204
    again = await client.delete(url, headers=accountant.headers)
    assert error_code(again) == (404, "not_found")
    theirs = elsewhere.caller("finance.accounts.view")
    items = (await client.get(ROLES, headers=theirs.headers)).json()
    assert [item["role"] for item in items if item["account"]] == ["bank"]


@pytest.mark.parametrize("role", AccountRole)
async def test_every_role_takes_an_account_of_its_types(
    client: Client, accountant: Caller, books: Books, role: AccountRole
) -> None:
    for account_type in AccountType:
        response = await _put(client, accountant, role, await books.account(account_type))
        expected = 200 if account_type in ROLE_TYPES[role] else 422
        assert response.status_code == expected, (role, account_type)
