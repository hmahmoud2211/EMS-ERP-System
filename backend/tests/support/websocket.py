"""A WebSocket client on the test's own event loop.

Starlette's test client runs the app on another loop, where the test's database connection can't
follow. This one speaks ASGI to the app directly, through every middleware, like `httpx` does.
"""

import asyncio
import json
from collections.abc import AsyncIterator, MutableMapping
from contextlib import asynccontextmanager, suppress
from typing import Any, Final

from fastapi import FastAPI

from tests.support.http import next_peer

_TIMEOUT_SECONDS: Final = 5


class SocketClient:
    def __init__(self) -> None:
        self.to_app: asyncio.Queue[MutableMapping[str, Any]] = asyncio.Queue()
        self.from_app: asyncio.Queue[MutableMapping[str, Any]] = asyncio.Queue()

    async def send(self, **message: Any) -> None:
        await self.to_app.put({"type": "websocket.receive", "text": json.dumps(message)})

    async def _next(self) -> MutableMapping[str, Any]:
        async with asyncio.timeout(_TIMEOUT_SECONDS):
            return await self.from_app.get()

    async def accepted(self) -> None:
        event = await self._next()
        assert event["type"] == "websocket.accept", event

    async def receive(self) -> dict[str, Any]:
        event = await self._next()
        assert event["type"] == "websocket.send", event
        message: dict[str, Any] = json.loads(event["text"])
        return message

    async def closed(self) -> int:
        """The code the app closed with."""
        event = await self._next()
        assert event["type"] == "websocket.close", event
        code: int = event["code"]
        return code


@asynccontextmanager
async def connected(app: FastAPI, path: str) -> AsyncIterator[SocketClient]:
    """A socket the app has accepted; it disconnects at the end."""
    client = SocketClient()
    scope = {
        "type": "websocket",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "scheme": "ws",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"testserver")],
        "client": (next_peer(), 50000),
        "server": ("testserver", 80),
        "subprotocols": [],
        "state": {},
    }
    await client.to_app.put({"type": "websocket.connect"})
    running = asyncio.create_task(app(scope, client.to_app.get, client.from_app.put))
    try:
        await client.accepted()
        yield client
    finally:
        await client.to_app.put({"type": "websocket.disconnect", "code": 1001})
        try:
            async with asyncio.timeout(_TIMEOUT_SECONDS):
                await running
        except TimeoutError:
            running.cancel()
            with suppress(asyncio.CancelledError):
                await running
            raise
