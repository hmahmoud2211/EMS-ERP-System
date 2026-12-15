"""Access and refresh tokens (SECURITY §3.3).

- Access token: a JWT signed with HS256. The `kid` header names the key, so keys rotate: the first
  configured key signs, and every configured key verifies. Keep a retired key configured for at
  least one access-token lifetime after the rotation.
- Refresh token: 256 random bits. Only its SHA-256 hash is stored.

Without `AUTH_JWT_KEYS` (development and tests only; the settings refuse it elsewhere) a random key
is made per process, so every access token ends when the process restarts.
"""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import cache
from typing import Final

import jwt

from app.core.config import Settings
from app.core.exceptions import AppError, ErrorCode

ALGORITHM: Final = "HS256"
REQUIRED_CLAIMS: Final = ["sub", "sid", "iat", "exp", "iss", "aud", "jti"]
EPHEMERAL_KEY_ID: Final = "ephemeral"


@dataclass(frozen=True)
class AccessClaims:
    user_id: uuid.UUID
    session_id: uuid.UUID
    expires_at: datetime


@dataclass(frozen=True)
class IssuedAccessToken:
    token: str
    expires_in: int


class AccessTokenCodec:
    def __init__(
        self,
        keys: tuple[tuple[str, str], ...],
        issuer: str,
        audience: str,
        lifetime: timedelta,
    ) -> None:
        self._signing_kid, self._signing_key = keys[0]
        self._keys = dict(keys)
        self._issuer = issuer
        self._audience = audience
        self._lifetime = lifetime

    def issue(self, user_id: uuid.UUID, session_id: uuid.UUID) -> IssuedAccessToken:
        now = datetime.now(UTC)
        claims = {
            "sub": str(user_id),
            "sid": str(session_id),
            "iat": now,
            "exp": now + self._lifetime,
            "iss": self._issuer,
            "aud": self._audience,
            "jti": str(uuid.uuid7()),
        }
        token = jwt.encode(
            claims, self._signing_key, algorithm=ALGORITHM, headers={"kid": self._signing_kid}
        )
        return IssuedAccessToken(token, int(self._lifetime.total_seconds()))

    def decode(self, token: str) -> AccessClaims:
        """The claims of a valid token; otherwise `token_expired` or `token_invalid`."""
        try:
            key = self._keys.get(jwt.get_unverified_header(token).get("kid", ""))
            if key is None:
                raise AppError(ErrorCode.TOKEN_INVALID)
            claims = jwt.decode(
                token,
                key,
                algorithms=[ALGORITHM],
                audience=self._audience,
                issuer=self._issuer,
                options={"require": REQUIRED_CLAIMS},
            )
            expires_at = datetime.fromtimestamp(claims["exp"], UTC)
            return AccessClaims(uuid.UUID(claims["sub"]), uuid.UUID(claims["sid"]), expires_at)
        except jwt.ExpiredSignatureError as error:
            raise AppError(ErrorCode.TOKEN_EXPIRED) from error
        except (jwt.InvalidTokenError, ValueError, TypeError) as error:
            raise AppError(ErrorCode.TOKEN_INVALID) from error


@cache
def _ephemeral_keys() -> tuple[tuple[str, str], ...]:
    return ((EPHEMERAL_KEY_ID, secrets.token_urlsafe(48)),)


@cache
def _codec(
    keys: tuple[tuple[str, str], ...], issuer: str, audience: str, minutes: int
) -> AccessTokenCodec:
    return AccessTokenCodec(keys, issuer, audience, timedelta(minutes=minutes))


def codec_for(settings: Settings) -> AccessTokenCodec:
    return _codec(
        settings.jwt_signing_keys or _ephemeral_keys(),
        settings.auth_jwt_issuer,
        settings.auth_jwt_audience,
        settings.auth_access_token_minutes,
    )


def new_opaque_token() -> tuple[str, bytes]:
    """A new 256-bit token and the hash to store: refresh, reset, and verification tokens."""
    token = secrets.token_urlsafe(32)
    return token, hash_token(token)


def hash_token(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()
