"""The request body size limit (SECURITY §10): `413 payload_too_large`, before the body is read."""

import json
from collections.abc import AsyncIterator

import httpx
import pytest
from fastapi import APIRouter
from pydantic import BaseModel
from starlette.types import Message, Receive, Scope, Send

from app.core.body_limit import BodySizeLimitMiddleware
from app.core.config import Settings
from tests.support.http import PUBLIC, app_with_routers, running_client

LIMIT = 16_384
router = APIRouter(prefix="/probes", tags=["probes"])


class Payload(BaseModel):
    text: str


@router.post("/echo", name="probes_echo", dependencies=PUBLIC)
async def echo(payload: Payload) -> dict[str, int]:
    return {"length": len(payload.text)}


@pytest.fixture
async def client(settings: Settings) -> AsyncIterator[httpx.AsyncClient]:
    limited = settings.model_copy(update={"request_body_max_bytes": LIMIT})
    async with running_client(app_with_routers(limited, router)) as test_client:
        yield test_client


def body(size: int) -> bytes:
    """A JSON body of exactly `size` bytes."""
    overhead = len(json.dumps({"text": ""}))
    return json.dumps({"text": "x" * (size - overhead)}).encode()


async def chunks(data: bytes) -> AsyncIterator[bytes]:
    for start in range(0, len(data), 4096):
        yield data[start : start + 4096]


async def test_a_body_at_the_limit_is_read(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/probes/echo", content=body(LIMIT), headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 200, response.text


async def test_a_declared_length_over_the_limit_is_refused(client: httpx.AsyncClient) -> None:
    response = await client.post(
        "/api/v1/probes/echo", content=body(LIMIT + 1), headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"
    assert response.headers["X-Request-ID"]


async def test_a_chunked_body_is_cut_off_at_the_limit(client: httpx.AsyncClient) -> None:
    """Without `Content-Length` the body is counted as it arrives."""
    response = await client.post(
        "/api/v1/probes/echo",
        content=chunks(body(LIMIT * 2)),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "payload_too_large"


async def test_a_declared_length_is_refused_without_reading_the_body() -> None:
    """The size check comes first: neither the body nor the app is touched."""
    sent: list[Message] = []

    async def app(scope: Scope, receive: Receive, send: Send) -> None:
        raise AssertionError("the app must not run")

    async def receive() -> Message:
        raise AssertionError("the body must not be read")

    async def send(message: Message) -> None:
        sent.append(message)

    scope: Scope = {
        "type": "http",
        "method": "POST",
        "path": "/api/v1/probes/echo",
        "headers": [(b"content-length", str(LIMIT * 1000).encode())],
    }
    await BodySizeLimitMiddleware(app, LIMIT)(scope, receive, send)
    assert sent[0]["status"] == 413
