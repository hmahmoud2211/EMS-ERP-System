"""A warehouse with two bins, moved through the API (D-162)."""

import uuid
from dataclasses import dataclass
from typing import Any

import httpx

from app.modules.inventory.tests.stocked import assert_reconciled
from app.modules.inventory.tests.support import (
    ISSUES,
    PRODUCTS,
    RECEIPTS,
    RETURNS,
    STOCK,
    TRANSFERS,
    Stockroom,
)
from tests.support.access import Caller


@dataclass
class Floor:
    client: httpx.AsyncClient
    stockroom: Stockroom
    caller: Caller
    warehouse_id: uuid.UUID
    here: uuid.UUID
    there: uuid.UUID

    async def post(self, url: str, body: dict[str, Any], caller: Caller | None = None) -> Any:
        headers = (caller or self.caller).headers | {"Idempotency-Key": str(uuid.uuid7())}
        return await self.client.post(url, json=body, headers=headers)

    def body(self, *lines: dict[str, Any], **values: Any) -> dict[str, Any]:
        return {"warehouse_id": str(self.warehouse_id), "lines": list(lines)} | values

    def line(self, product_id: uuid.UUID, quantity: str, **values: Any) -> dict[str, Any]:
        line = {"product_id": str(product_id), "quantity": quantity}
        return line | {"location_id": str(self.here)} | values

    async def receive(self, product_id: uuid.UUID, quantity: str, **values: Any) -> Any:
        line = self.line(product_id, quantity, **values)
        return await self.post(RECEIPTS, self.body(line))

    async def issue(self, product_id: uuid.UUID, quantity: str, **values: Any) -> Any:
        return await self.post(ISSUES, self.body(self.line(product_id, quantity, **values)))

    async def transfer(self, product_id: uuid.UUID, quantity: str, **values: Any) -> Any:
        """From here to there."""
        line = {"product_id": str(product_id), "quantity": quantity} | {
            "from_location_id": str(self.here),
            "to_location_id": str(self.there),
        }
        body = self.body(line | values, to_warehouse_id=str(self.warehouse_id))
        return await self.post(TRANSFERS, body)

    async def give_back(self, move_id: str, quantity: str) -> Any:
        line = {"move_id": move_id, "quantity": quantity, "location_id": str(self.here)}
        return await self.post(RETURNS, self.body(line))

    async def held(self, product_id: uuid.UUID) -> dict[uuid.UUID, str]:
        """How much each bin has."""
        params = {"product_id": str(product_id)}
        response = await self.client.get(STOCK, params=params, headers=self.caller.headers)
        items = response.json()["items"]
        return {uuid.UUID(item["location"]["id"]): item["quantity"] for item in items}

    async def average(self, product_id: uuid.UUID) -> str:
        url = f"{PRODUCTS}/{product_id}/stock"
        response = await self.client.get(url, headers=self.caller.headers)
        amount: str = response.json()["average_cost"]["amount"]
        return amount

    async def reconciled(self) -> None:
        await assert_reconciled(self.stockroom.session, self.stockroom.organization_id)


def done(response: httpx.Response) -> dict[str, Any]:
    """The one move of an operation that was recorded."""
    assert response.status_code == 201, response.text
    [move] = response.json()["moves"]
    result: dict[str, Any] = move
    return result
