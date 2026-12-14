"""Refresh-token rotation and reuse detection (SECURITY §3.4).

- An unused token is exchanged for a new one, and marked used.
- A used token presented again within 30 seconds, while its successor is still unused, gets a new
  successor: the client most likely lost the previous response on a mobile network.
- Any other reuse, including a revoked token, means the token was copied: the whole session is
  revoked and the event is written to the login history.

The session row is locked first and the token row second, so concurrent refreshes of one session
run one at a time.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Final, NoReturn

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ErrorCode
from app.core.security import SessionEndReason
from app.modules.auth.enums import LoginEventType
from app.modules.auth.models import AuthSession, RefreshToken
from app.modules.auth.repositories.sessions import SessionRepository
from app.modules.auth.services.events import ClientInfo, record_event
from app.modules.auth.services.issuing import IssuedTokens, is_usable, issue_tokens
from app.modules.auth.services.tokens import hash_token
from app.modules.users.interface import UserStatus
from app.shared.models.audit import SecurityEventType
from app.shared.services.audit import record_security_event
from app.shared.services.rate_limit import RateLimit, RateLimiter, subject

PER_SESSION: Final = RateLimit("auth_refresh.session", limit=30, window_seconds=60)
REUSE_INTERVAL: Final = timedelta(seconds=30)


def _invalid() -> AppError:
    return AppError(ErrorCode.TOKEN_INVALID)


class RefreshService:
    def __init__(self, session: AsyncSession, settings: Settings, limiter: RateLimiter) -> None:
        self.session = session
        self.settings = settings
        self.limiter = limiter
        self.repository = SessionRepository(session)

    async def refresh(self, token: str, client: ClientInfo) -> IssuedTokens:
        token_hash = hash_token(token)
        session_id = await self.repository.session_id_of(token_hash)
        if session_id is None:
            raise _invalid()
        await self.limiter.enforce(PER_SESSION, subject(session_id))
        auth_session = await self.repository.get_session(session_id, for_update=True)
        record = await self.repository.token_for_update(token_hash)
        now = datetime.now(UTC)
        if auth_session is None or record is None:
            raise _invalid()
        await self._check_account(auth_session)
        if not is_usable(auth_session, now):
            raise _invalid()
        if record.revoked_at is not None:
            await self._reuse_detected(auth_session, client, now)
        if record.expires_at <= now:
            raise _invalid()
        if record.used_at is None:
            record.used_at = now
        else:
            await self._replace_lost_successor(auth_session, record, client, now)
        auth_session.last_seen_at = now
        auth_session.ip_address = client.ip_address or auth_session.ip_address
        auth_session.app_version = client.app_version or auth_session.app_version
        tokens = issue_tokens(self.session, self.settings, auth_session, now, record.id)
        await self.session.commit()
        return tokens

    async def _check_account(self, auth_session: AuthSession) -> None:
        state = await self.repository.access_state(auth_session.user_id, auth_session.id)
        if state is None:
            raise _invalid()
        if state.status == UserStatus.SUSPENDED:
            raise AppError(ErrorCode.ACCOUNT_SUSPENDED)

    async def _replace_lost_successor(
        self, auth_session: AuthSession, record: RefreshToken, client: ClientInfo, now: datetime
    ) -> None:
        successor = None
        if record.used_at is not None and now - record.used_at <= REUSE_INTERVAL:
            successor = await self.repository.unused_successor(record.id)
        if successor is None:
            await self._reuse_detected(auth_session, client, now)
        successor.revoked_at = now

    async def _reuse_detected(
        self, auth_session: AuthSession, client: ClientInfo, now: datetime
    ) -> NoReturn:
        user_id: uuid.UUID = auth_session.user_id
        await self.repository.revoke(
            SessionEndReason.REUSE_DETECTED, now, user_id=user_id, session_id=auth_session.id
        )
        record_event(
            self.session,
            LoginEventType.TOKEN_REUSE,
            client,
            user_id=user_id,
            session_id=auth_session.id,
            device_id=auth_session.device_id,
        )
        record_security_event(
            self.session,
            SecurityEventType.TOKEN_REUSE,
            user_id=user_id,
            details={"session_id": auth_session.id},
        )
        await self.session.commit()
        raise _invalid()
