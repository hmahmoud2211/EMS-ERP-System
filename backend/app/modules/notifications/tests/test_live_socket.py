"""The live socket's rules, with the app, the verifier, and Redis faked (API_CONVENTIONS §14)."""

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator, Awaitable
from contextlib import suppress
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from app.core.exceptions import AppError, ErrorCode
from app.core.security import Principal
from app.modules.notifications.services import live_socket
from app.modules.notifications.services.live_socket import (
    CloseCode,
    DisconnectedError,
    LiveSocket,
)

USER = uuid.uuid7()


class FakeSocket:
    """The app's end of the socket."""

    def __init__(self) -> None:
        self.inbox: asyncio.Queue[str | None] = asyncio.Queue()
        self.sent: list[dict[str, Any]] = []
        self.codes: list[int] = []

    async def receive_text(self) -> str:
        text = await self.inbox.get()
        if text is None:
            raise DisconnectedError
        return text

    async def send_text(self, data: str) -> None:
        self.sent.append(json.loads(data))

    async def close(self, code: int) -> None:
        self.codes.append(int(code))

    def say(self, **message: Any) -> None:
        self.inbox.put_nowait(json.dumps(message))

    def authenticate(self, token: str) -> None:
        self.say(type="auth", data={"access_token": token})


@dataclass
class Server:
    """Who each token names, or why it is refused; and the user's channel."""

    tokens: dict[str, Principal | ErrorCode] = field(default_factory=dict)
    channel: asyncio.Queue[str | Exception] = field(default_factory=asyncio.Queue)
    subscribed: list[uuid.UUID] = field(default_factory=list)
    unsubscribed: int = 0
    verified: list[str] = field(default_factory=list)

    async def verify(self, token: str) -> Principal:
        self.verified.append(token)
        known = self.tokens.get(token, ErrorCode.TOKEN_INVALID)
        if isinstance(known, ErrorCode):
            raise AppError(known)
        return known

    async def subscribe(self, user_id: uuid.UUID) -> AsyncIterator[str]:
        self.subscribed.append(user_id)
        try:
            while True:
                item = await self.channel.get()
                if isinstance(item, Exception):
                    raise item
                yield item
        finally:
            self.unsubscribed += 1


@pytest.fixture
def socket() -> FakeSocket:
    return FakeSocket()


@pytest.fixture
def server() -> Server:
    return Server({"good": Principal(USER)})


def _live(socket: FakeSocket, server: Server, check_every: float = 60) -> LiveSocket:
    return LiveSocket(socket, server.verify, server.subscribe, check_every)


async def _finished(work: Awaitable[None]) -> None:
    await asyncio.wait_for(work, timeout=5)


async def _until(condition: Any) -> None:
    async with asyncio.timeout(5):
        while not condition():  # noqa: ASYNC110  # The fakes signal nothing.
            await asyncio.sleep(0.005)


async def test_forwards_the_users_messages_after_authenticating(
    socket: FakeSocket, server: Server
) -> None:
    running = asyncio.create_task(_live(socket, server).run())
    socket.authenticate("good")
    await _until(lambda: server.subscribed)
    assert server.subscribed == [USER]
    (greeting,) = socket.sent
    assert (greeting["type"], greeting["data"]) == ("auth.ok", {})
    server.channel.put_nowait('{"type": "notification.created"}')
    socket.say(type="ping")
    await _until(lambda: len(socket.sent) == 2)
    assert socket.sent[1] == {"type": "notification.created"}
    assert not running.done()
    socket.inbox.put_nowait(None)
    await _finished(running)
    assert socket.codes == []
    assert server.unsubscribed == 1


async def test_nothing_is_said_before_authenticating(
    socket: FakeSocket, server: Server, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(live_socket, "AUTH_TIMEOUT_SECONDS", 0.02)
    await _finished(_live(socket, server).run())
    assert (socket.sent, socket.codes) == ([], [CloseCode.AUTH_TIMEOUT])
    assert server.subscribed == []


async def test_leaving_before_authenticating_ends_quietly(
    socket: FakeSocket, server: Server
) -> None:
    socket.inbox.put_nowait(None)
    await _finished(_live(socket, server).run())
    assert (socket.sent, socket.codes) == ([], [])


@pytest.mark.parametrize(
    "first",
    [
        '{"type": "ping"}',
        '{"type": "auth"}',
        '{"type": "auth", "data": {"access_token": 5}}',
        '{"type": "subscribe", "data": {"access_token": "good"}}',
        "not json",
        '{"type": "auth", "data": {"access_token": "forged"}}',
        '{"type": "auth", "data": {"access_token": "suspended"}}',
        '{"type": "auth", "data": {"access_token": "expired"}}',
    ],
)
async def test_the_first_message_must_carry_a_usable_token(
    socket: FakeSocket, server: Server, first: str
) -> None:
    server.tokens["suspended"] = ErrorCode.ACCOUNT_SUSPENDED
    server.tokens["expired"] = ErrorCode.TOKEN_EXPIRED
    socket.inbox.put_nowait(first)
    await _finished(_live(socket, server).run())
    assert (socket.sent, socket.codes) == ([], [CloseCode.UNAUTHENTICATED])
    assert server.subscribed == []


async def test_a_required_password_change_comes_first(socket: FakeSocket, server: Server) -> None:
    server.tokens["good"] = Principal(USER, password_change_required=True)
    socket.authenticate("good")
    await _finished(_live(socket, server).run())
    assert (socket.sent, socket.codes) == ([], [CloseCode.FORBIDDEN])


@pytest.mark.parametrize(
    ("message", "code"),
    [
        ({"type": "subscribe"}, CloseCode.POLICY_VIOLATION),
        ({"type": "auth", "data": {"access_token": "someone-else"}}, CloseCode.FORBIDDEN),
        ({"type": "auth", "data": {"access_token": "forged"}}, CloseCode.FORBIDDEN),
        ({"type": "auth", "data": {"access_token": "expired"}}, CloseCode.UNAUTHENTICATED),
    ],
    ids=["unknown", "another-user", "forged", "expired"],
)
async def test_a_wrong_later_message_closes_the_socket(
    socket: FakeSocket, server: Server, message: dict[str, Any], code: CloseCode
) -> None:
    server.tokens |= {"someone-else": Principal(uuid.uuid7()), "expired": ErrorCode.TOKEN_EXPIRED}
    socket.authenticate("good")
    socket.say(**message)
    await _finished(_live(socket, server).run())
    assert socket.codes == [code]
    assert server.unsubscribed == len(server.subscribed)


async def test_a_refreshed_token_replaces_the_old_one(socket: FakeSocket, server: Server) -> None:
    """After a refresh, the old token may end: later checks use the new one."""
    server.tokens["newer"] = Principal(USER)
    running = asyncio.create_task(_live(socket, server, check_every=0.05).run())
    socket.authenticate("good")
    await _until(lambda: server.subscribed)
    socket.authenticate("newer")
    await _until(lambda: "newer" in server.verified)
    server.tokens["good"] = ErrorCode.TOKEN_INVALID
    checks = len(server.verified)
    await _until(lambda: len(server.verified) >= checks + 2)
    assert set(server.verified[checks:]) == {"newer"}
    assert (running.done(), socket.codes) == (False, [])
    running.cancel()
    with suppress(asyncio.CancelledError):
        await running
    assert server.unsubscribed == 1


async def test_an_ended_session_is_noticed_within_the_interval(
    socket: FakeSocket, server: Server
) -> None:
    running = asyncio.create_task(_live(socket, server, check_every=0.02).run())
    socket.authenticate("good")
    await _until(lambda: server.subscribed)
    server.tokens["good"] = ErrorCode.TOKEN_INVALID
    await _finished(running)
    assert socket.codes == [CloseCode.FORBIDDEN]


async def test_an_expired_token_is_noticed_when_it_expires(
    socket: FakeSocket, server: Server
) -> None:
    """Without waiting for the next check, a minute later."""

    class Expiring(Server):
        async def verify(self, token: str) -> Principal:
            if self.verified:
                raise AppError(ErrorCode.TOKEN_EXPIRED)
            return await super().verify(token)

    soon = datetime.now(UTC) + timedelta(seconds=0.05)
    expiring = Expiring({"good": Principal(USER, expires_at=soon)})
    socket.authenticate("good")
    await _finished(_live(socket, expiring).run())
    assert socket.codes == [CloseCode.UNAUTHENTICATED]


async def test_losing_redis_closes_the_socket_so_the_app_reconnects(
    socket: FakeSocket, server: Server, caplog: pytest.LogCaptureFixture
) -> None:
    server.channel.put_nowait(ConnectionError("synthetic"))
    socket.authenticate("good")
    with caplog.at_level(logging.WARNING, logger="ems.live"):
        await _finished(_live(socket, server).run())
    assert socket.codes == [CloseCode.SERVER_ERROR]
    (record,) = [r for r in caplog.records if r.name == "ems.live"]
    assert record.__dict__["error"] == "ConnectionError"


async def test_a_send_to_an_app_that_left_ends_quietly(
    socket: FakeSocket, server: Server, caplog: pytest.LogCaptureFixture
) -> None:
    async def gone(data: str) -> None:
        raise DisconnectedError

    running = asyncio.create_task(_live(socket, server).run())
    socket.authenticate("good")
    await _until(lambda: server.subscribed)
    socket.send_text = gone  # type: ignore[method-assign]
    server.channel.put_nowait('{"type": "notification.created"}')
    await _finished(running)
    assert (socket.codes, caplog.records) == ([], [])


def test_the_token_never_shows_in_a_repr(socket: FakeSocket, server: Server) -> None:
    live = _live(socket, server)
    live.token = "synthetic-token"
    assert "synthetic-token" not in repr(live)
