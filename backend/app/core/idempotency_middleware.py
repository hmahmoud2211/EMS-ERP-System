"""Runs a keyed POST in one transaction and holds its response until that commits (D-087).

Pure ASGI, inside the request context and the body size limit. A POST under /api/v1 with an
`Idempotency-Key` header gets its own connection and transaction, which the request's database
session joins (`get_db_session`). The response is held back while the claimed key's result is
stored and everything commits, so the client never sees a success that was not kept. If the
commit fails, the request context answers `500 internal_error` instead, and nothing was kept.

Whatever the status, the transaction commits, as a request without a key would have: a route may
keep a record of a failure, such as a failed sign-in, and still answer 4xx. Only an unhandled
exception rolls it back.

The route's background tasks run inside the transaction, as the response comes out. What must wait
for the commit, such as emails, goes on `IdempotencyContext.after_commit` and runs once the client
has the response, as a background task does without a key.
"""

import uuid
from typing import Final

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.error_handlers import error_response, field_detail
from app.core.exceptions import ErrorCode, FieldErrorCode
from app.core.idempotency import API_V1_PREFIX, IDEMPOTENCY_HEADER, IdempotencyContext
from app.shared.services import idempotency

RETRY_AFTER_SECONDS: Final = "1"


class ResponseBuffer:
    """An ASGI `send` that keeps the response, and an ASGI app that sends it on later."""

    def __init__(self) -> None:
        self.start: Message | None = None
        self.chunks: list[bytes] = []

    async def send(self, message: Message) -> None:
        if message["type"] == "http.response.start":
            self.start = message
        elif message["type"] == "http.response.body":
            self.chunks.append(message.get("body", b""))

    @property
    def status(self) -> int:
        return int(self.start["status"]) if self.start else 500

    @property
    def headers(self) -> Headers:
        return Headers(raw=self.start["headers"] if self.start else [])

    @property
    def body(self) -> bytes:
        return b"".join(self.chunks)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if self.start is None:
            msg = "The application sent no response"
            raise RuntimeError(msg)
        await send(self.start)
        await send({"type": "http.response.body", "body": self.body})


def _parse_key(raw: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(raw)
    except ValueError:
        return None


class IdempotencyMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        raw_key = _keyed_post(scope)
        if raw_key is None:
            await self.app(scope, receive, send)
            return
        key = _parse_key(raw_key)
        if key is None:
            detail = field_detail(IDEMPOTENCY_HEADER, FieldErrorCode.INVALID_FORMAT)
            response = error_response(ErrorCode.MALFORMED_REQUEST, 400, details=[detail])
            await response(scope, receive, send)
            return
        engine = scope["app"].state.resources.engine
        async with engine.connect() as connection, connection.begin() as transaction:
            if not await idempotency.try_lock(connection, key):
                await transaction.rollback()
                response = error_response(
                    ErrorCode.REQUEST_IN_PROGRESS,
                    409,
                    headers={"Retry-After": RETRY_AFTER_SECONDS},
                )
                await response(scope, receive, send)
                return
            context = IdempotencyContext(key, connection)
            scope.setdefault("state", {})["idempotency"] = context
            buffer = ResponseBuffer()
            await self.app(scope, receive, buffer.send)
            await idempotency.store_response(context, buffer.status, buffer.body, buffer.headers)
        # Committed: only now may the client learn that the request succeeded.
        await buffer(scope, receive, send)
        for task in context.after_commit:
            await task()


def _keyed_post(scope: Scope) -> str | None:
    """The raw key of a POST under /api/v1, or None for any other request."""
    if scope["type"] != "http" or scope["method"] != "POST":
        return None
    if not scope["path"].startswith(f"{API_V1_PREFIX}/"):
        return None
    return Headers(scope=scope).get(IDEMPOTENCY_HEADER)
