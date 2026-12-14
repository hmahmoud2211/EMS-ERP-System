"""Request and assertion helpers for the module's API tests."""

from typing import Any

import httpx

from app.modules.organizations.tests.endpoints import Endpoint
from app.modules.organizations.tests.factories import OrgRecords
from tests.support.access import Caller


def error_code(response: httpx.Response) -> tuple[int, str]:
    """`(status, error code)` of an error envelope."""
    code: str = response.json()["error"]["code"]
    return response.status_code, code


def field_errors(response: httpx.Response) -> set[tuple[str, str]]:
    """`{(field, field code)}` of an error envelope's details."""
    details: list[dict[str, Any]] = response.json()["error"]["details"]
    return {(detail["field"], detail["code"]) for detail in details}


async def send(
    client: httpx.AsyncClient,
    endpoint: Endpoint,
    headers: dict[str, str],
    records: OrgRecords | None = None,
) -> httpx.Response:
    """Calls `endpoint` on `records` (random ids when omitted) with its valid request body."""
    return await client.request(
        endpoint.method, endpoint.url(records), headers=headers, json=endpoint.payload(records)
    )


async def send_as(
    client: httpx.AsyncClient, endpoint: Endpoint, caller: Caller, records: OrgRecords
) -> httpx.Response:
    return await send(client, endpoint, caller.headers, records)
