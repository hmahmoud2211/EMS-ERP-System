"""Products in global search (D-094)."""

import uuid

import httpx

from app.modules.inventory.tests.support import Stockroom
from tests.support.access import Caller


async def found(client: httpx.AsyncClient, caller: Caller, term: str) -> list[uuid.UUID]:
    response = await client.get("/api/v1/search", params={"q": term}, headers=caller.headers)
    assert response.status_code == 200, response.text
    return [uuid.UUID(item["entity_id"]) for item in response.json()["items"]]


async def test_finds_a_product_by_what_is_written_on_it(
    client: httpx.AsyncClient, stockroom: Stockroom, elsewhere: Stockroom, reader: Caller
) -> None:
    product_id = await stockroom.product(
        name_ar="مقياس الأهرام", part_number="7ME-6520", model_number="SF-100", barcode="622-118"
    )
    await elsewhere.product(part_number="7ME-6520")
    for term in ("الاهرام", "7me-6520", "SF-100", "622-118", "PRD-TEST"):
        assert await found(client, reader, term) == [product_id], term


async def test_finds_nothing_without_the_permission(
    client: httpx.AsyncClient, stockroom: Stockroom
) -> None:
    await stockroom.product(name_en="Zeta")
    assert await found(client, stockroom.caller(await stockroom.person()), "zeta") == []
