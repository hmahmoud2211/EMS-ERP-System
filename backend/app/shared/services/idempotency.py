"""Claiming an `Idempotency-Key`, replaying a completed request, and storing one (D-087).

The policies and the request context are in `app.core.idempotency`. A keyed POST goes like this:

1. `IdempotencyMiddleware` opens the request's transaction and takes an advisory lock on the key.
   Another request with the same key, while the first runs, gets `409 request_in_progress`.
2. The route's access rule calls `claim_idempotency_key` once it knows the caller. A completed
   request with the same scope (user, method, route template, key) is replayed, or refused with
   `409 idempotency_conflict` when this request differs from it. Otherwise the key is claimed.
3. The route runs. A service's commit only releases a savepoint inside the request's transaction.
4. The middleware stores a 2xx response under the claim and commits it with the route's changes.

A failed request stores nothing, so the client may retry it with the same key.

What is stored of a request is a keyed hash (D-100): with a plain one, whoever can read the
database could guess the one part of a body that isn't stored readable, such as a national ID.
"""

import json
import logging
import uuid
from datetime import timedelta
from typing import Any, Final
from urllib.parse import parse_qsl, urlencode

from fastapi import Request
from fastapi.routing import APIRoute
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncSession
from starlette.datastructures import Headers
from starlette.responses import JSONResponse, Response

from app.core.exceptions import AppError, ErrorCode
from app.core.idempotency import (
    API_V1_PREFIX,
    REPLAYED_HEADER,
    Claim,
    IdempotencyContext,
    IdempotencyPolicy,
    idempotency_context,
    route_policy,
)
from app.core.resources import get_resources
from app.shared.repositories import idempotency as repository
from app.shared.services.encryption import secret_box_for
from app.shared.services.locks import lock_key

logger = logging.getLogger("ems.idempotency")

KEY_LIFETIME: Final = timedelta(hours=24)
# The response headers a replay repeats, besides the body and the status.
KEPT_RESPONSE_HEADERS: Final = ("location",)
_CLAIMING_POLICIES: Final = (IdempotencyPolicy.REQUIRED, IdempotencyPolicy.OPTIONAL)


class IdempotentReplay(Exception):  # noqa: N818  # Not an error: it carries a stored response.
    """The request already completed: the handler answers with the stored response."""

    def __init__(self, status: int, body: Any, headers: dict[str, str]) -> None:
        super().__init__(status)
        self.status = status
        self.body = body
        self.headers = headers


def request_identity(
    method: str, path: str, query: str, organization: str | None, body: bytes
) -> bytes:
    """What makes two requests the same: method, path, sorted query, organization header, and the
    exact body. Each part is length-prefixed, so no two requests run together."""
    canonical_query = urlencode(sorted(parse_qsl(query, keep_blank_values=True)))
    parts = [part.encode() for part in (method, path, canonical_query, organization or "")]
    return b"".join([*(len(part).to_bytes(8, "big") + part for part in parts), body])


async def try_lock(connection: AsyncConnection, key: uuid.UUID) -> bool:
    """Takes the key's lock for the transaction, without waiting. Keys are random UUIDs, so the
    lock needs no user: two users never share one by chance."""
    locked = await connection.scalar(
        select(func.pg_try_advisory_xact_lock(lock_key("idempotency", key)))
    )
    return bool(locked)


async def claim_idempotency_key(
    request: Request, session: AsyncSession, user_id: uuid.UUID
) -> None:
    """Replays or refuses a repeated request, or claims the key. Called by the access rules."""
    context = idempotency_context(request)
    route = request.scope.get("route")
    if context is None or not isinstance(route, APIRoute):
        return
    if route_policy(route) not in _CLAIMING_POLICIES:
        return
    endpoint = f"{request.method} {API_V1_PREFIX}{route.path}"
    box = secret_box_for(get_resources(request.app).settings)
    identity = request_identity(
        request.method,
        request.url.path,
        request.url.query,
        request.headers.get("x-organization-id"),
        await request.body(),
    )
    stored = await repository.find_active(session, user_id, endpoint, context.key)
    if stored is not None:
        if not box.is_hash_of(stored.request_hash, identity):
            raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT)
        raise IdempotentReplay(
            stored.response_status, stored.response_body, stored.response_headers
        )
    context.claim = Claim(user_id, endpoint, box.keyed_hash(identity))


async def store_response(
    context: IdempotencyContext, status: int, body: bytes, headers: Headers
) -> None:
    """Keeps a claimed request's 2xx response for replays, in the request's own transaction."""
    claim = context.claim
    if claim is None or not 200 <= status < 300:
        return
    if body and not headers.get("content-type", "").startswith("application/json"):
        # Every API response is JSON; a route that streams a file must be marked unsupported.
        logger.warning("idempotent response not stored", extra={"endpoint": claim.endpoint})
        return
    kept = {name: headers[name] for name in KEPT_RESPONSE_HEADERS if name in headers}
    response = (status, json.loads(body) if body else None, kept)
    await repository.store(context.connection, context.key, claim, response, KEY_LIFETIME)


def replay_response(replay: IdempotentReplay) -> Response:
    headers = {**replay.headers, REPLAYED_HEADER: "true"}
    if replay.body is None:
        return Response(status_code=replay.status, headers=headers)
    return JSONResponse(replay.body, status_code=replay.status, headers=headers)


async def delete_expired(session: AsyncSession) -> int:
    return await repository.delete_expired(session)
