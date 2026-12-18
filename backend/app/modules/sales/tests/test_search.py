"""Quotations in global search: those the caller's own list shows (D-094, D-126)."""

import uuid

import httpx

from app.modules.sales.permissions import VIEW
from app.modules.sales.tests.support import Quoting, reach_of
from tests.support.access import Caller


async def found(client: httpx.AsyncClient, caller: Caller, term: str) -> list[uuid.UUID]:
    response = await client.get("/api/v1/search", params={"q": term}, headers=caller.headers)
    assert response.status_code == 200, response.text
    return [uuid.UUID(item["entity_id"]) for item in response.json()["items"]]


async def test_finds_a_quotation_by_title_and_number(
    client: httpx.AsyncClient, quoting: Quoting, manager: Caller
) -> None:
    quotation_id = await quoting.quotation(await quoting.person(), title="Zeta pumping station")
    number = (await quoting.reload(quotation_id)).number
    for term in ("zeta", number):
        assert await found(client, manager, term) == [quotation_id], term
    response = await client.get("/api/v1/search", params={"q": "zeta"}, headers=manager.headers)
    [item] = response.json()["items"]
    assert item["link"] == f"/sales/quotations/{quotation_id}"


async def test_finds_only_what_the_caller_sees(client: httpx.AsyncClient, quoting: Quoting) -> None:
    engineer, colleague, outsider = [await quoting.person() for _ in range(3)]
    mine = await quoting.quotation(engineer, title="Zeta one")
    await quoting.quotation(colleague, title="Zeta two")
    caller = quoting.caller(engineer, VIEW, over=reach_of(engineer))
    assert await found(client, caller, "zeta") == [mine]
    assert await found(client, quoting.caller(outsider), "zeta") == []
