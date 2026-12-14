"""Request helpers for the users tests: each one reads the account's current version first."""

import uuid
from typing import Any

import httpx

from app.modules.users.tests.endpoints import USERS
from tests.support.access import Caller


async def read(client: httpx.AsyncClient, caller: Caller, user_id: uuid.UUID) -> dict[str, Any]:
    response = await client.get(f"{USERS}/{user_id}", headers=caller.headers)
    assert response.status_code == 200, response.text
    record: dict[str, Any] = response.json()
    return record


async def act(
    client: httpx.AsyncClient, caller: Caller, user_id: uuid.UUID, action: str, **body: Any
) -> httpx.Response:
    """An account action (`suspend`, `reactivate`, `unlock`) at the current version."""
    version = (await read(client, caller, user_id))["version"]
    url = f"{USERS}/{user_id}/actions/{action}"
    return await client.post(url, headers=caller.headers, json=body | {"version": version})
