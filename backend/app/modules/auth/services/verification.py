"""Verifying the account's email address (SECURITY §3.6).

The signed-in user asks for a link; it goes to the account's current address and works once, for
24 hours. The token records the address it was sent to, so it stops working if the address
changes in between. Changing the address clears the verification (`users`).
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ErrorCode
from app.modules.auth.exceptions import AuthError, auth_error
from app.modules.auth.models import EmailVerificationToken
from app.modules.auth.repositories.tokens import OneTimeTokenRepository
from app.modules.auth.services.events import ClientInfo
from app.modules.auth.services.tokens import hash_token, new_opaque_token
from app.modules.users.interface import get_recovery_account, mark_email_verified
from app.shared.services.email import EmailQueue, compose
from app.shared.services.rate_limit import RateLimit, RateLimiter, subject

VERIFICATION_TOKEN_LIFETIME: Final = timedelta(hours=24)
REQUEST_PER_USER: Final = RateLimit(
    "auth_sensitive.verification_user", limit=3, window_seconds=3600
)
CONFIRM_PER_IP: Final = RateLimit("auth_email_token.verification_ip", limit=10, window_seconds=900)


class EmailVerificationService:
    def __init__(self, session: AsyncSession, settings: Settings, limiter: RateLimiter) -> None:
        self.session = session
        self.settings = settings
        self.limiter = limiter
        self.tokens = OneTimeTokenRepository(session, EmailVerificationToken)

    async def request(self, user_id: uuid.UUID, emails: EmailQueue) -> None:
        await self.limiter.enforce(REQUEST_PER_USER, subject(str(user_id)))
        account = await get_recovery_account(self.session, user_id)
        if account is None:
            raise AppError(ErrorCode.AUTHENTICATION_REQUIRED)
        if account.email_verified:
            raise auth_error(AuthError.EMAIL_ALREADY_VERIFIED)
        token, token_hash = new_opaque_token()
        expires_at = datetime.now(UTC) + VERIFICATION_TOKEN_LIFETIME
        await self.tokens.replace(
            EmailVerificationToken(
                user_id=account.id,
                email=account.email,
                token_hash=token_hash,
                expires_at=expires_at,
            )
        )
        await self.session.commit()
        hours = int(VERIFICATION_TOKEN_LIFETIME.total_seconds()) // 3600
        emails.queue(
            compose(
                "auth.email_verification",
                account.locale,
                account.email,
                {"name": account.display_name, "hours": hours},
                action_url=f"{self.settings.email_link_base_url}verify-email?token={token}",
            )
        )

    async def confirm(self, token: str, client: ClientInfo) -> None:
        await self.limiter.enforce(CONFIRM_PER_IP, subject(client.ip_address))
        verification = await self.tokens.usable(hash_token(token), datetime.now(UTC))
        if verification is None or not await mark_email_verified(
            self.session, verification.user_id, verification.email
        ):
            raise auth_error(AuthError.VERIFICATION_TOKEN_INVALID)
        await self.tokens.discard(verification.user_id)
        await self.session.commit()
