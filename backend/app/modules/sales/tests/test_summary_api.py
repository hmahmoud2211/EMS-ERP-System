"""The quotations' figures, such as Home's (D-132). All synthetic."""

from decimal import Decimal
from typing import Any

import httpx

from app.modules.sales.permissions import VIEW
from app.modules.sales.tests.support import QUOTATIONS, Quoting, reach_of
from tests.support.access import Caller

SUMMARY = f"{QUOTATIONS}/summary"


async def _summary(client: httpx.AsyncClient, caller: Caller, **params: str) -> dict[str, Any]:
    response = await client.get(SUMMARY, headers=caller.headers, params=params)
    assert response.status_code == 200, response.text
    return {each["status"]: each for each in response.json()["statuses"]}


async def test_counts_and_adds_up_each_status_by_currency(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    owner = await quoting.person()
    await quoting.quotation(owner, "sent")
    await quoting.quotation(owner, "sent", total=Decimal("2500.50"))
    await quoting.quotation(owner, "sent", currency_code="USD", total=Decimal("300.00"))
    await quoting.quotation(owner, "accepted")

    statuses = await _summary(client, manager)
    assert list(statuses) == ["sent", "accepted"]
    assert statuses["sent"]["count"] == 3
    assert statuses["sent"]["values"] == [
        {"amount": "3500.5000", "currency": "EGP"},
        {"amount": "300.0000", "currency": "USD"},
    ]
    assert statuses["accepted"] == {
        "status": "accepted",
        "count": 1,
        "values": [{"amount": "1000.0000", "currency": "EGP"}],
    }
    # The list's filters apply.
    assert list(await _summary(client, manager, status="accepted")) == ["accepted"]


async def test_counts_only_what_the_caller_sees(
    client: httpx.AsyncClient, quoting: Quoting
) -> None:
    person, other = await quoting.person(), await quoting.person()
    await quoting.quotation(person, "sent")
    await quoting.quotation(other, "sent")
    narrow = quoting.caller(person, VIEW, "crm.view", over=reach_of(person))
    assert (await _summary(client, narrow))["sent"]["count"] == 1
    nobody = quoting.caller(await quoting.person(), VIEW, "crm.view", over=reach_of())
    assert await _summary(client, nobody) == {}
