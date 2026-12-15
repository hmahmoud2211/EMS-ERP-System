"""Exchange rates: one for each currency and day, and never of the base currency (§7)."""

from datetime import timedelta
from typing import Any

import httpx
import pytest

from app.modules.finance.tests.support import DAY, RATES, Books
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

type Client = httpx.AsyncClient


async def _create(client: Client, caller: Caller, **values: Any) -> httpx.Response:
    body = {"currency_code": "USD", "rate_date": DAY.isoformat(), "rate": "50.125"} | values
    return await client.post(RATES, headers=caller.headers, json=body)


async def test_enters_a_rate_and_corrects_it(client: Client, accountant: Caller) -> None:
    created = await _create(client, accountant, currency_code="usd")
    assert created.status_code == 201, created.text
    body = created.json()
    url = f"{RATES}/{body['id']}"
    assert created.headers["Location"].endswith(url)
    assert (body["currency_code"], body["rate_date"], body["rate"]) == (
        "USD",
        DAY.isoformat(),
        "50.12500000",
    )
    corrected = {"version": 1, "rate": "49.00000001"}
    changed = await client.patch(url, headers=accountant.headers, json=corrected)
    assert (changed.json()["rate"], changed.json()["version"]) == ("49.00000001", 2)
    stale = await client.patch(url, headers=accountant.headers, json=corrected)
    assert error_code(stale) == (409, "version_conflict")
    assert (await client.delete(url, headers=accountant.headers)).status_code == 204
    assert error_code(await client.get(url, headers=accountant.headers)) == (404, "not_found")


@pytest.mark.parametrize(
    ("values", "problem"),
    [
        ({"rate": "0"}, ("rate", "out_of_range")),
        ({"rate": "-1"}, ("rate", "out_of_range")),
        ({"rate": "1.123456789"}, ("rate", "out_of_range")),
        ({"rate": 50.125}, ("rate", "invalid_format")),
        ({"rate": 50}, ("rate", "invalid_format")),
        ({"rate": "1e2"}, ("rate", "invalid_format")),
        ({"currency_code": "EGP"}, ("currency_code", "invalid_choice")),
        ({"currency_code": "XXX"}, ("currency_code", "invalid_reference")),
        ({"currency_code": "JPY"}, ("currency_code", "inactive_reference")),
    ],
)
async def test_refuses_a_rate_that_makes_no_sense(
    client: Client, accountant: Caller, values: dict[str, Any], problem: tuple[str, str]
) -> None:
    response = await _create(client, accountant, **values)
    assert error_code(response) == (422, "validation_error")
    assert field_errors(response) == {problem}


async def test_there_is_one_rate_for_each_day(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    await elsewhere.rate("USD", "48")
    assert (await _create(client, accountant)).status_code == 201
    again = await _create(client, accountant)
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("rate_date", "not_unique")}
    tomorrow = (DAY + timedelta(days=1)).isoformat()
    assert (await _create(client, accountant, rate_date=tomorrow)).status_code == 201
    assert (await _create(client, accountant, currency_code="EUR")).status_code == 201


async def test_lists_the_latest_first(
    client: Client, accountant: Caller, books: Books, elsewhere: Books
) -> None:
    await elsewhere.rate("USD", "48")
    for currency, rate, days in (("USD", "50", 0), ("EUR", "55", 0), ("USD", "51", 1)):
        await books.rate(currency, rate, DAY + timedelta(days=days))

    async def rates(**params: str) -> list[tuple[str, str]]:
        response = await client.get(RATES, headers=accountant.headers, params=params)
        return [(item["currency_code"], item["rate"]) for item in response.json()["items"]]

    latest = [("USD", "51.00000000"), ("EUR", "55.00000000"), ("USD", "50.00000000")]
    assert await rates() == latest
    assert await rates(currency_code="USD") == [latest[0], latest[2]]
    assert await rates(rate_date__lte=DAY.isoformat()) == latest[1:]
