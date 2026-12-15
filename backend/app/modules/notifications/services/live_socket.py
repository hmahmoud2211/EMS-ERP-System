"""The app's live socket (API_CONVENTIONS §14, D-033, D-091).

The app connects, then sends `{"type": "auth", "data": {"access_token": "…"}}` within 5 seconds;
the token never travels in the URL. The server answers `auth.ok`, then forwards the messages
published on the user's channel. It re-checks the token every minute, so a revoked session or a
suspended account is closed within a minute (`4403`), and closes an expired token (`4401`). An
account that must change its password first is refused (`4403`), as on other routes.

After a refresh the app sends `auth` again with the new token, of the same user. Its only other
message is `ping`, which keeps the connection open; anything else closes the socket (`1008`). When
the server itself fails, such as when Redis goes away, it closes with `1011` and the app reconnects.
"""

import asyncio
import json
import logging
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import IntEnum
from typing import Any, Final, Literal, Protocol

from pydantic import BaseModel, ValidationError

from app.core.exceptions import AppError, ErrorCode
from app.core.security import Principal

logger = logging.getLogger("ems.live")

AUTH_TIMEOUT_SECONDS: Final = 5.0
CHECK_EVERY_SECONDS: Final = 60.0


class CloseCode(IntEnum):
    POLICY_VIOLATION = 1008
    SERVER_ERROR = 1011
    UNAUTHENTICATED = 4401
    FORBIDDEN = 4403
    AUTH_TIMEOUT = 4408


class Socket(Protocol):
    async def receive_text(self) -> str:
        """Raises `DisconnectedError` when the app went away."""
        ...

    async def send_text(self, data: str) -> None:
        """Raises `DisconnectedError` when the app went away."""
        ...

    async def close(self, code: int) -> None: ...


class DisconnectedError(Exception):
    """The app went away."""


class _Token(BaseModel):
    access_token: str


class _Auth(BaseModel):
    type: Literal["auth"]
    data: _Token


class _Ping(BaseModel):
    type: Literal["ping"]


type Verify = Callable[[str], Awaitable[Principal]]
type Subscribe = Callable[[uuid.UUID], AsyncIterator[str]]


@dataclass
class LiveSocket:
    socket: Socket
    verify: Verify
    subscribe: Subscribe
    check_every: float = CHECK_EVERY_SECONDS
    principal: Principal | None = None
    token: str = field(default="", repr=False)

    async def run(self) -> None:
        try:
            first = await asyncio.wait_for(self.socket.receive_text(), AUTH_TIMEOUT_SECONDS)
        except TimeoutError:
            await self.socket.close(CloseCode.AUTH_TIMEOUT)
            return
        except DisconnectedError:
            return
        if not await self._authenticate(
            first, CloseCode.UNAUTHENTICATED, CloseCode.UNAUTHENTICATED
        ):
            return
        await self.socket.send_text(_envelope("auth.ok"))
        await self._serve(self.user_id)

    @property
    def user_id(self) -> uuid.UUID:
        if self.principal is None:
            msg = "Not authenticated yet"
            raise RuntimeError(msg)
        return self.principal.user_id

    async def _serve(self, user_id: uuid.UUID) -> None:
        tasks = {
            asyncio.ensure_future(self._listen()),
            asyncio.ensure_future(self._forward(user_id)),
            asyncio.ensure_future(self._watch()),
        }
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            errors = [error for task in done if (error := task.exception()) is not None]
            if any(not isinstance(error, DisconnectedError) for error in errors):
                names = sorted({type(error).__name__ for error in errors})
                logger.warning("live socket failed", extra={"error": ", ".join(names)})
                await self.socket.close(CloseCode.SERVER_ERROR)
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _listen(self) -> None:
        """The app's messages: a new token after a refresh, or a ping."""
        while True:
            try:
                text = await self.socket.receive_text()
            except DisconnectedError:
                return
            try:
                _Ping.model_validate_json(text)
                continue
            except ValidationError:
                pass
            if not await self._authenticate(text, CloseCode.FORBIDDEN, CloseCode.POLICY_VIOLATION):
                return

    async def _forward(self, user_id: uuid.UUID) -> None:
        async for message in self.subscribe(user_id):
            await self.socket.send_text(message)

    async def _watch(self) -> None:
        """Re-checks the token every `check_every` seconds and when it expires."""
        while True:
            wait = self.check_every
            expires_at = self.principal.expires_at if self.principal is not None else None
            if expires_at is not None:
                left = (expires_at - datetime.now(UTC)).total_seconds()
                wait = max(0.0, min(wait, left))
            await asyncio.sleep(wait)
            if not await self._check(self.token, CloseCode.FORBIDDEN):
                return

    async def _authenticate(self, text: str, refused: CloseCode, malformed: CloseCode) -> bool:
        try:
            message = _Auth.model_validate_json(text)
        except ValidationError:
            await self.socket.close(malformed)
            return False
        return await self._check(message.data.access_token, refused)

    async def _check(self, token: str, refused: CloseCode) -> bool:
        """Verifies the token; on failure closes the socket and answers False."""
        try:
            principal = await self.verify(token)
        except AppError as error:
            expired = error.code == ErrorCode.TOKEN_EXPIRED
            await self.socket.close(CloseCode.UNAUTHENTICATED if expired else refused)
            return False
        other_user = self.principal is not None and principal.user_id != self.principal.user_id
        if other_user or principal.password_change_required:
            await self.socket.close(CloseCode.FORBIDDEN)
            return False
        self.principal, self.token = principal, token
        return True


def _envelope(kind: str, data: dict[str, Any] | None = None) -> str:
    sent_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    return json.dumps(
        {"id": str(uuid.uuid7()), "type": kind, "data": data or {}, "sent_at": sent_at}
    )
