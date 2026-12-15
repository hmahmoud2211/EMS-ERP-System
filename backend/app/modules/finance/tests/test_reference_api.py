"""Analytic accounts, partners, and the finance settings."""

from typing import Any

import httpx
import pytest

from app.modules.finance.enums import PartnerKind
from app.modules.finance.tests.support import API, SETTINGS, Books
from app.modules.organizations.interface import Organization
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

type Client = httpx.AsyncClient


async def _items(client: Client, caller: Caller, path: str, **params: str) -> list[dict[str, Any]]:
    response = await client.get(f"{API}/{path}", headers=caller.headers, params=params)
    assert response.status_code == 200, response.text
    items: list[dict[str, Any]] = response.json()["items"]
    return items


async def test_lists_analytic_accounts(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    await elsewhere.analytic_account(code="OTHER")
    water = await books.analytic_account(code="P-2", name_ar="محطة مياه")
    await books.analytic_account(code="P-1", is_active=False)
    items = await _items(client, accountant, "analytic-accounts")
    assert [item["code"] for item in items] == ["P-1", "P-2"]
    [active] = await _items(client, accountant, "analytic-accounts", status="active")
    assert (active["id"], active["source_type"]) == (str(water), "projects.project")
    [found] = await _items(client, accountant, "analytic-accounts", q="محطه")
    assert found == active


async def test_lists_partners(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    await elsewhere.partner(name_en="Elsewhere")
    await books.partner(name_en="Synthetic B")
    await books.partner(PartnerKind.SUPPLIER, name_en="Synthetic A")
    items = await _items(client, accountant, "finance-partners")
    assert [item["name_en"] for item in items] == ["Synthetic A", "Synthetic B"]
    suppliers = await _items(client, accountant, "finance-partners", partner_kind="supplier")
    assert [item["name_en"] for item in suppliers] == ["Synthetic A"]


async def test_sets_the_dual_control_amount_and_clears_it(
    client: Client, accountant: Caller, elsewhere: Books
) -> None:
    await elsewhere.threshold("7")
    url, headers = SETTINGS, accountant.headers
    unset = {"base_currency_code": "EGP", "dual_control_threshold": None}
    assert (await client.get(url, headers=headers)).json() == unset
    for sent, kept in (("1500.50", "1500.5000"), ("0", "0.0000"), (None, None)):
        response = await client.put(url, headers=headers, json={"dual_control_threshold": sent})
        assert response.status_code == 200, response.text
        assert response.json() == unset | {"dual_control_threshold": kept}
        assert (await client.get(url, headers=headers)).json() == response.json()


@pytest.mark.parametrize(
    ("threshold", "code"),
    [("-1", "out_of_range"), ("1.005", "out_of_range"), (100, "invalid_format")],
)
async def test_refuses_an_amount_that_makes_no_sense(
    client: Client, accountant: Caller, threshold: Any, code: str
) -> None:
    body = {"dual_control_threshold": threshold}
    response = await client.put(SETTINGS, headers=accountant.headers, json=body)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {("dual_control_threshold", code)}


async def test_the_amount_must_be_sent(client: Client, accountant: Caller) -> None:
    response = await client.put(SETTINGS, headers=accountant.headers, json={})
    assert field_errors(response) == {("dual_control_threshold", "required")}


async def test_the_amount_has_the_decimals_of_the_base_currency(
    client: Client, accountant: Caller, books: Books
) -> None:
    await books.change(Organization, books.organization_id, base_currency_code="OMR")
    body = {"dual_control_threshold": "1.005"}
    response = await client.put(SETTINGS, headers=accountant.headers, json=body)
    assert response.json()["base_currency_code"] == "OMR"
    assert response.json()["dual_control_threshold"] == "1.0050"
