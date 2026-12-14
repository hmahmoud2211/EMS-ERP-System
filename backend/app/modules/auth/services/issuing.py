"""Opening sessions and issuing tokens, shared by sign-in and refresh (SECURITY §3.3)."""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.auth.models import AuthSession, RefreshToken
from app.modules.auth.services.events import ClientInfo
from app.modules.auth.services.tokens import codec_for, new_opaque_token
from app.modules.users.interface import UserSummary

SESSION_LIFETIME: Final = timedelta(days=90)
IDLE_TIMEOUT: Final = timedelta(days=30)
REFRESH_TOKEN_LIFETIME: Final = timedelta(days=30)


@dataclass(frozen=True)
class IssuedTokens:
    access_token: str
    expires_in: int
    refresh_token: str
    session_id: uuid.UUID


@dataclass(frozen=True)
class SignedIn:
    """A finished sign-in: with the password alone, or after a second factor."""

    tokens: IssuedTokens
    user: UserSummary
    password_change_required: bool


def open_session(
    session: AsyncSession,
    user_id: uuid.UUID,
    client: ClientInfo,
    now: datetime,
    *,
    device_id: uuid.UUID | None,
    device_name: str | None,
    mfa_verified: bool = False,
) -> AuthSession:
    auth_session = AuthSession(
        id=uuid.uuid7(),
        user_id=user_id,
        device_id=device_id,
        device_name=device_name,
        platform=client.platform,
        app_version=client.app_version,
        ip_address=client.ip_address,
        last_seen_at=now,
        expires_at=now + SESSION_LIFETIME,
        authenticated_at=now,
        mfa_verified_at=now if mfa_verified else None,
    )
    session.add(auth_session)
    return auth_session


def is_usable(auth_session: AuthSession, now: datetime) -> bool:
    """Not revoked, not past its absolute lifetime, and used within the idle timeout."""
    return (
        auth_session.revoked_at is None
        and auth_session.expires_at > now
        and auth_session.last_seen_at + IDLE_TIMEOUT > now
    )


def issue_tokens(
    session: AsyncSession,
    settings: Settings,
    auth_session: AuthSession,
    now: datetime,
    rotated_from_id: uuid.UUID | None = None,
) -> IssuedTokens:
    """A new access token and a new refresh token in the session's chain."""
    token, token_hash = new_opaque_token()
    session.add(
        RefreshToken(
            session_id=auth_session.id,
            token_hash=token_hash,
            rotated_from_id=rotated_from_id,
            issued_at=now,
            expires_at=min(now + REFRESH_TOKEN_LIFETIME, auth_session.expires_at),
        )
    )
    access = codec_for(settings).issue(auth_session.user_id, auth_session.id)
    return IssuedTokens(access.token, access.expires_in, token, auth_session.id)
