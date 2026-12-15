"""The authenticated principal (ARCHITECTURE §6.1, SECURITY §3).

The kernel defines what a principal is and how a route obtains one. The auth module registers the
authenticator that verifies access tokens (P1-09). Without one, every protected route answers 401:
the API fails closed.

An authenticator returns None when the request carries no credentials. It raises `token_expired`,
`token_invalid`, or `account_suspended` when the credentials are present but unusable.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import HTTPConnection

from app.core.database import DbSession
from app.core.exceptions import AppError, ErrorCode
from app.core.request_context import user_id_var
from app.shared.registries import get_registry


@dataclass(frozen=True)
class Principal:
    """The user a request acts for. Authorization data comes from the permission resolver.

    `session_id` is the sign-in session the access token belongs to. While
    `password_change_required` is set, only self-service routes are allowed (D-063).
    `authenticated_at` is when the user last proved who they are in this session, by signing in
    or re-authenticating; sensitive actions need it to be recent (step-up, SECURITY §3.7).
    `expires_at` is when the access token expires, which a long-lived connection must respect.
    """

    user_id: uuid.UUID
    session_id: uuid.UUID | None = None
    password_change_required: bool = False
    authenticated_at: datetime | None = None
    expires_at: datetime | None = None


# Returns the principal for valid credentials, or None when the request carries none.
type Authenticator = Callable[[Request, AsyncSession], Awaitable[Principal | None]]
# Returns the principal for an access token that arrived some other way than a header, such as a
# WebSocket's first message (D-091); raises like an authenticator when the token is unusable.
type TokenVerifier = Callable[[HTTPConnection, AsyncSession, str], Awaitable[Principal]]


class SessionEndReason(StrEnum):
    """Why a sign-in session ended (SECURITY §3.5), stored on the session."""

    LOGOUT = "logout"
    USER = "user"  # The user ended it from their session list.
    ADMIN = "admin"
    SUSPENSION = "suspension"
    PASSWORD_CHANGE = "password_change"  # noqa: S105  # A reason code, not a credential.
    REUSE_DETECTED = "reuse_detected"


# Revokes a user's sign-in sessions, except `keep`, for `reason`; returns how many it revoked.
# `auth` registers it, so `users` can end sessions (suspension, password change) without importing
# `auth` (ARCHITECTURE §6.3).
type SessionRevoker = Callable[
    [AsyncSession, uuid.UUID, SessionEndReason, uuid.UUID | None], Awaitable[int]
]


async def get_principal(request: Request, session: DbSession) -> Principal:
    authenticator = get_registry(request.app).authenticator
    principal = await authenticator(request, session) if authenticator is not None else None
    if principal is None:
        raise AppError(ErrorCode.AUTHENTICATION_REQUIRED, headers={"WWW-Authenticate": "Bearer"})
    user_id_var.set(str(principal.user_id))
    return principal


CurrentPrincipal = Annotated[Principal, Depends(get_principal)]


@dataclass(frozen=True)
class SessionRevocation:
    """The registered session revoker. Without `auth` installed there are no sessions to end."""

    revoker: SessionRevoker | None

    async def revoke(
        self,
        session: AsyncSession,
        user_id: uuid.UUID,
        reason: SessionEndReason,
        keep: uuid.UUID | None = None,
    ) -> int:
        if self.revoker is None:
            return 0
        return await self.revoker(session, user_id, reason, keep)


def get_session_revocation(request: Request) -> SessionRevocation:
    return SessionRevocation(get_registry(request.app).session_revoker)


Sessions = Annotated[SessionRevocation, Depends(get_session_revocation)]
