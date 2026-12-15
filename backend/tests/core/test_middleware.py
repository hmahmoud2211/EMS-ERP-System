"""Request id, standard headers, and the access log (API_CONVENTIONS §8, SECURITY §12)."""

import ipaddress
import logging
import uuid
from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import APIRouter

from app.core.config import Settings
from app.core.middleware import USER_AGENT_MAX, client_ip
from app.core.request_context import client_ip_var, user_agent_var
from tests.support.http import PUBLIC, app_with_routers, running_client

router = APIRouter(prefix="/echo", tags=["echo"], dependencies=PUBLIC)


@router.get("/client", name="echo_client")
async def get_client() -> dict[str, str | None]:
    return {"ip": client_ip_var.get(), "user_agent": user_agent_var.get()}


@router.get("/{item_id}", name="echo_get_item")
async def get_item(item_id: str) -> dict[str, str]:
    return {"item_id": item_id}


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    async with running_client(app_with_routers(settings, router)) as test_client:
        yield test_client


async def test_generates_a_uuid7_request_id_when_none_is_sent(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/echo/1")
    assert uuid.UUID(response.headers["x-request-id"]).version == 7


async def test_echoes_a_valid_client_request_id(client: httpx.AsyncClient) -> None:
    request_id = str(uuid.uuid4())
    response = await client.get("/api/v1/echo/1", headers={"x-request-id": request_id})
    assert response.headers["x-request-id"] == request_id


async def test_replaces_an_invalid_client_request_id(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/v1/echo/1", headers={"x-request-id": "<script>"})
    assert uuid.UUID(response.headers["x-request-id"]).version == 7


async def test_api_responses_are_not_cacheable(client: httpx.AsyncClient) -> None:
    api = await client.get("/api/v1/echo/1")
    health = await client.get("/health/live")
    assert api.headers["cache-control"] == "no-store"
    assert "cache-control" not in health.headers
    assert api.headers["content-language"] == "en"


async def test_access_log_names_the_operation_without_ids_or_query(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="ems.access"):
        await client.get(
            "/api/v1/echo/SYNTHETIC-ID-42?token=synthetic-secret",
            headers={"x-client-version": "1.0.0", "x-client-platform": "ios"},
        )
    (record,) = [r for r in caplog.records if r.name == "ems.access"]
    fields = vars(record)
    assert fields["operation"] == "echo_get_item"
    assert fields["method"] == "GET"
    assert fields["status"] == 200
    assert fields["client_version"] == "1.0.0"
    assert "SYNTHETIC-ID-42" not in str(fields)
    assert "synthetic-secret" not in str(fields)


async def test_health_requests_are_logged_at_debug_only(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="ems.access"):
        await client.get("/health/live")
    assert [r for r in caplog.records if r.name == "ems.access"] == []


async def test_plain_starlette_routes_are_named_by_their_endpoint(
    client: httpx.AsyncClient, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO, logger="ems.access"):
        await client.get("/api/v1/docs")
    (record,) = [r for r in caplog.records if r.name == "ems.access"]
    assert vars(record)["operation"] == "swagger_ui_html"


@pytest.mark.parametrize(
    ("client", "expected"),
    [
        (("198.18.0.7", 50000), "198.18.0.7"),
        (("2001:DB8:0:0::0001", 50000), "2001:db8::1"),
        (("testclient", 50000), None),
        (None, None),
    ],
)
def test_client_ip_is_normalized_or_none(
    client: tuple[str, int] | None, expected: str | None
) -> None:
    assert client_ip({"type": "http", "client": client}) == expected


async def test_the_client_context_lives_for_one_request(client: httpx.AsyncClient) -> None:
    agent = "SyntheticAgent/" + "x" * USER_AGENT_MAX
    response = await client.get("/api/v1/echo/client", headers={"user-agent": agent})
    body = response.json()
    # Test clients get their peer address from 198.18.0.0/15 (TESTING §5).
    assert ipaddress.ip_address(body["ip"]) in ipaddress.ip_network("198.18.0.0/15")
    assert body["user_agent"] == agent[:USER_AGENT_MAX]
    assert (client_ip_var.get(), user_agent_var.get()) == (None, None)
