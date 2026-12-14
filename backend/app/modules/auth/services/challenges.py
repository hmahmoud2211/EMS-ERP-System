"""The second step of sign-in with MFA (SECURITY §3.2, §3.7).

A right password gives a challenge token: single use, 5 minutes, at most 5 codes. The code is a
TOTP code, never accepted twice, or a recovery code, used up. Codes are limited per user too, so
guessing a 6-digit code stays impractical even with the password.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ErrorCode
from app.modules.auth.enums import LoginEventType
from app.modules.auth.exceptions import AuthError, auth_error
from app.modules.auth.models import MfaChallenge
from app.modules.auth.repositories.tokens import OneTimeTokenRepository
from app.modules.auth.services.events import ClientInfo, record_event
from app.modules.auth.services.issuing import SignedIn, issue_tokens, open_session
from app.modules.auth.services.tokens import hash_token, new_opaque_token
from app.modules.users.interface import (
    get_recovery_account,
    get_user_summary,
    verify_second_factor,
)
from app.shared.services.email import EmailQueue
from app.shared.services.rate_limit import RateLimit, RateLimiter, subject

CHALLENGE_LIFETIME: Final = timedelta(minutes=5)
MAX_ATTEMPTS: Final = 5
# The sign-in limit per IP (`auth_login`) covers this step too; `login` counts with the same one.
LOGIN_PER_IP: Final = RateLimit("auth_login.ip", limit=20, window_seconds=60)
PER_USER: Final = RateLimit("auth_login.mfa_user", limit=5, window_seconds=300)


@dataclass(frozen=True)
class ChallengeIssued:
    challenge_token: str
    expires_in: int


async def issue_challenge(
    session: AsyncSession,
    user_id: uuid.UUID,
    now: datetime,
    *,
    device_id: uuid.UUID | None,
    device_name: str | None,
    password_change_required: bool,
) -> ChallengeIssued:
    """A new challenge for the user; their earlier ones stop working."""
    token, token_hash = new_opaque_token()
    challenge = MfaChallenge(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=now + CHALLENGE_LIFETIME,
        device_id=device_id,
        device_name=device_name,
        password_change_required=password_change_required,
    )
    await OneTimeTokenRepository(session, MfaChallenge).replace(challenge)
    return ChallengeIssued(token, int(CHALLENGE_LIFETIME.total_seconds()))


class MfaVerifyService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        limiter: RateLimiter,
        emails: EmailQueue,
    ) -> None:
        self.session = session
        self.settings = settings
        self.limiter = limiter
        self.emails = emails
        self.challenges = OneTimeTokenRepository(session, MfaChallenge)

    async def verify(self, challenge_token: str, code: str, client: ClientInfo) -> SignedIn:
        await self.limiter.enforce(LOGIN_PER_IP, subject(client.ip_address))
        now = datetime.now(UTC)
        challenge = await self.challenges.usable(hash_token(challenge_token), now)
        if challenge is None or challenge.attempts >= MAX_ATTEMPTS:
            raise auth_error(AuthError.MFA_CHALLENGE_INVALID)
        user_id = challenge.user_id
        await self.limiter.enforce(PER_USER, subject(user_id))
        account = await get_recovery_account(self.session, user_id)
        if account is None or not account.is_active:
            raise AppError(ErrorCode.ACCOUNT_SUSPENDED)
        check = await verify_second_factor(
            self.session, self.settings, user_id, code, allow_recovery_code=True, emails=self.emails
        )
        if not check.ok:
            challenge.attempts += 1
            record_event(
                self.session,
                LoginEventType.MFA_FAILURE,
                client,
                user_id=user_id,
                device_id=challenge.device_id,
            )
            await self.session.commit()
            raise AppError(ErrorCode.INVALID_CREDENTIALS)
        challenge.used_at = now
        auth_session = open_session(
            self.session,
            user_id,
            client,
            now,
            device_id=challenge.device_id,
            device_name=challenge.device_name,
            mfa_verified=True,
        )
        tokens = issue_tokens(self.session, self.settings, auth_session, now)
        await self.session.flush()
        record_event(
            self.session,
            LoginEventType.LOGIN_SUCCESS,
            client,
            user_id=user_id,
            session_id=auth_session.id,
            device_id=challenge.device_id,
        )
        await self.session.commit()
        user = await get_user_summary(self.session, user_id)
        if user is None:
            raise AppError(ErrorCode.INVALID_CREDENTIALS)
        return SignedIn(tokens, user, challenge.password_change_required)
