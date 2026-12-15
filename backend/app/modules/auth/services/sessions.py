"""The user's own sessions, logout, and ending sessions for other modules (SECURITY §3.5)."""

import ipaddress
import uuid
from datetime import UTC, datetime

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.requests import HTTPConnection

from app.core.exceptions import AppError, ErrorCode
from app.core.resources import get_resources
from app.core.security import Principal, SessionEndReason
from app.modules.auth.enums import ClientPlatform, LoginEventType
from app.modules.auth.models import AuthSession
from app.modules.auth.repositories.sessions import SessionRepository
from app.modules.auth.schemas.auth import SessionRead
from app.modules.auth.services.events import ClientInfo, record_event
from app.modules.auth.services.tokens import codec_for
from app.modules.users.interface import UserStatus

_IPV4_PREFIX = 24
_IPV6_PREFIX = 48
# RFC 6750 §3: tells the client to sign in again or refresh.
INVALID_TOKEN_CHALLENGE = 'Bearer error="invalid_token"'  # noqa: S105  # A header, not a secret.


def ip_network(address: object) -> str | None:
    """The /24 (IPv4) or /48 (IPv6) network of an address, so the full address is never shown."""
    if address is None:
        return None
    ip = ipaddress.ip_address(str(address).split("/")[0])
    prefix = _IPV4_PREFIX if ip.version == 4 else _IPV6_PREFIX
    return str(ipaddress.ip_network(f"{ip}/{prefix}", strict=False))


def _session_read(auth_session: AuthSession, current_id: uuid.UUID | None) -> SessionRead:
    return SessionRead(
        id=auth_session.id,
        device_name=auth_session.device_name,
        platform=ClientPlatform(auth_session.platform) if auth_session.platform else None,
        app_version=auth_session.app_version,
        ip_network=ip_network(auth_session.ip_address),
        created_at=auth_session.created_at,
        last_seen_at=auth_session.last_seen_at,
        expires_at=auth_session.expires_at,
        current=auth_session.id == current_id,
    )


class SessionService:
    def __init__(self, session: AsyncSession, principal: Principal) -> None:
        self.session = session
        self.principal = principal
        self.repository = SessionRepository(session)

    async def live(self) -> list[SessionRead]:
        sessions = await self.repository.active_sessions(self.principal.user_id, datetime.now(UTC))
        return [_session_read(s, self.principal.session_id) for s in sessions]

    async def end(self, session_id: uuid.UUID, client: ClientInfo) -> None:
        """Ends one of the user's own live sessions; any other id is `404 not_found`."""
        await self._end(session_id, SessionEndReason.USER, client)

    async def end_others(self) -> None:
        """Every live session of the user except the current one."""
        await revoke_user_sessions(
            self.session, self.principal.user_id, SessionEndReason.USER, self.principal.session_id
        )
        await self.session.commit()

    async def logout(self, client: ClientInfo) -> None:
        if self.principal.session_id is None:
            raise AppError(ErrorCode.NOT_FOUND)
        await self._end(self.principal.session_id, SessionEndReason.LOGOUT, client)

    async def _end(
        self, session_id: uuid.UUID, reason: SessionEndReason, client: ClientInfo
    ) -> None:
        user_id = self.principal.user_id
        now = datetime.now(UTC)
        ended = await self.repository.revoke(reason, now, user_id=user_id, session_id=session_id)
        if not ended:
            raise AppError(ErrorCode.NOT_FOUND)
        record_event(
            self.session, LoginEventType.LOGOUT, client, user_id=user_id, session_id=session_id
        )
        await self.session.commit()


async def revoke_user_sessions(
    session: AsyncSession,
    user_id: uuid.UUID,
    reason: SessionEndReason,
    keep: uuid.UUID | None,
) -> int:
    """The kernel's session revoker: ends every live session of the user except `keep`."""
    ended = await SessionRepository(session).revoke(
        reason, datetime.now(UTC), user_id=user_id, keep=keep
    )
    return len(ended)


def _bearer_token(request: Request) -> str | None:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    token = token.strip()
    return token if scheme.lower() == "bearer" and token else None


async def authenticate(request: Request, session: AsyncSession) -> Principal | None:
    """The kernel's authenticator: a valid access token of a live session of an active account.

    The session and account are read on every request, so logout, revocation, and suspension take
    effect at once (SECURITY §3.3). A Redis cache can take this read later (D-063).
    """
    token = _bearer_token(request)
    if token is None:
        return None
    try:
        return await verify_access_token(request, session, token)
    except AppError as error:
        if error.code in {ErrorCode.TOKEN_INVALID, ErrorCode.TOKEN_EXPIRED}:
            error.headers.setdefault("WWW-Authenticate", INVALID_TOKEN_CHALLENGE)
        raise


async def verify_access_token(
    connection: HTTPConnection, session: AsyncSession, token: str
) -> Principal:
    """The kernel's token verifier, which `authenticate` uses too: the principal of a valid access
    token of a live session of an active account (D-091)."""
    claims = codec_for(get_resources(connection.app).settings).decode(token)
    state = await SessionRepository(session).access_state(claims.user_id, claims.session_id)
    # Suspension ends the sessions too; the client is told why (SECURITY §3.5).
    if state is not None and state.status == UserStatus.SUSPENDED:
        raise AppError(ErrorCode.ACCOUNT_SUSPENDED)
    if state is None or state.revoked_at is not None or state.expires_at <= datetime.now(UTC):
        raise AppError(ErrorCode.TOKEN_INVALID)
    return Principal(
        claims.user_id,
        claims.session_id,
        state.must_change_password,
        authenticated_at=state.authenticated_at,
        expires_at=claims.expires_at,
    )
