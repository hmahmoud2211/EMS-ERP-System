"""`Idempotency-Key` (API_CONVENTIONS §9, D-030, D-087): each route's policy and a request's key.

Every POST route has a policy, published in OpenAPI as `x-idempotency`:

- `optional`, the default: a key is honoured when the client sends one.
- `required`: the route adds `Depends(require_idempotency_key)`, and a request without a key is
  refused. For financial postings, stock moves, payroll runs, and offline-sync creates.
- `unsupported`: public routes, and routes that add `Depends(idempotency_unsupported)` because
  their request or response carries credentials, which must never be stored. Nothing is stored or
  replayed; the middleware, which runs before routing, still checks the key and locks it.

`IdempotencyMiddleware` runs a keyed request in one database transaction (`IdempotencyContext`),
and the route's access rule claims the key once the caller is known (`claim_idempotency_key`).
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final

from fastapi import Request
from fastapi.routing import APIRoute
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode

IDEMPOTENCY_HEADER: Final = "Idempotency-Key"
REPLAYED_HEADER: Final = "Idempotent-Replayed"
OPENAPI_EXTENSION: Final = "x-idempotency"
# The route templates in OpenAPI and in the stored keys start with it (API_CONVENTIONS §1).
API_V1_PREFIX: Final = "/api/v1"


class IdempotencyPolicy(StrEnum):
    REQUIRED = "required"
    OPTIONAL = "optional"
    UNSUPPORTED = "unsupported"


@dataclass(frozen=True, slots=True)
class Claim:
    """The scope a request claimed its key in, and what the request was."""

    user_id: uuid.UUID
    # `POST /api/v1/<route template>`.
    endpoint: str
    request_hash: bytes


@dataclass(slots=True)
class IdempotencyContext:
    """A keyed request: its key and the transaction it runs in, open until the response is ready."""

    key: uuid.UUID
    connection: AsyncConnection
    # Set when the route claimed the key; the middleware then stores a 2xx response.
    claim: Claim | None = None
    # Work that must wait for the commit, such as emails; run after the response is sent.
    after_commit: list[Callable[[], Awaitable[None]]] = field(default_factory=list)


def idempotency_context(request: Request) -> IdempotencyContext | None:
    context: IdempotencyContext | None = getattr(request.state, "idempotency", None)
    return context


def route_policy(route: APIRoute) -> IdempotencyPolicy | None:
    """The policy `build_api_router` published for the route; None for anything but POST."""
    value = (route.openapi_extra or {}).get(OPENAPI_EXTENSION)
    return IdempotencyPolicy(value) if value is not None else None


def key_missing_error() -> AppError:
    detail = field_detail(IDEMPOTENCY_HEADER, FieldErrorCode.REQUIRED)
    return AppError(ErrorCode.MALFORMED_REQUEST, details=[detail])


class RequireIdempotencyKey:
    """Marks a route `required`; refuses a request that carries no key."""

    async def __call__(self, request: Request) -> None:
        if idempotency_context(request) is None:
            raise key_missing_error()


class IdempotencyUnsupported:
    """Marks a route `unsupported`: its request or response carries credentials."""

    async def __call__(self) -> None:
        return None


require_idempotency_key = RequireIdempotencyKey()
idempotency_unsupported = IdempotencyUnsupported()
