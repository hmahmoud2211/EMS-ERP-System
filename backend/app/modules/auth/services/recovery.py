"""Password reset by email (SECURITY §3.6).

Asking for a reset always answers the same, whether or not the identifier matches an account, so
the endpoint can't be used to find accounts. Only an active account gets an email. The link holds
a single-use token that works for 30 minutes. Using it sets the new password, under the same
policy as a change, and signs out every device.
"""

from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.security import SessionEndReason
from app.modules.auth.enums import LoginEventType
from app.modules.auth.exceptions import AuthError, auth_error
from app.modules.auth.models import PasswordResetToken
from app.modules.auth.repositories.tokens import OneTimeTokenRepository
from app.modules.auth.services.events import ClientInfo, record_event
from app.modules.auth.services.identifiers import account_id_for, normalize_identifier
from app.modules.auth.services.sessions import revoke_user_sessions
from app.modules.auth.services.tokens import hash_token, new_opaque_token
from app.modules.users.interface import (
    get_recovery_account,
    reset_password,
)
from app.shared.models.audit import SecurityEventType
from app.shared.services.account_policy import AccountPolicies
from app.shared.services.audit import record_security_event
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.email import EmailQueue, compose
from app.shared.services.rate_limit import RateLimit, RateLimiter, subject

RESET_TOKEN_LIFETIME: Final = timedelta(minutes=30)
REQUEST_PER_IDENTIFIER: Final = RateLimit(
    "auth_sensitive.reset_identifier", limit=3, window_seconds=3600
)
REQUEST_PER_IP: Final = RateLimit("auth_sensitive.reset_ip", limit=20, window_seconds=3600)
CONFIRM_PER_IP: Final = RateLimit("auth_email_token.reset_ip", limit=10, window_seconds=900)


class PasswordResetService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        limiter: RateLimiter,
        emails: EmailQueue,
        *,
        policies: AccountPolicies | None = None,
        configuration: ConfigurationSource | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.limiter = limiter
        self.policies = policies or AccountPolicies()
        self.configuration = configuration
        self.emails = emails
        self.tokens = OneTimeTokenRepository(session, PasswordResetToken)

    async def request(self, raw_identifier: str, client: ClientInfo) -> None:
        identifier = normalize_identifier(raw_identifier)
        await self.limiter.enforce(REQUEST_PER_IP, subject(client.ip_address))
        await self.limiter.enforce(REQUEST_PER_IDENTIFIER, subject(identifier))
        user_id = await account_id_for(self.session, identifier, self.configuration)
        account = await get_recovery_account(self.session, user_id) if user_id else None
        record_event(
            self.session,
            LoginEventType.PASSWORD_RESET_REQUESTED,
            client,
            user_id=account.id if account else None,
            identifier=identifier,
        )
        if account is None or not account.is_active:
            await self.session.commit()
            return
        token, token_hash = new_opaque_token()
        now = datetime.now(UTC)
        await self.tokens.replace(
            PasswordResetToken(
                user_id=account.id, token_hash=token_hash, expires_at=now + RESET_TOKEN_LIFETIME
            )
        )
        await self.session.commit()
        minutes = int(RESET_TOKEN_LIFETIME.total_seconds()) // 60
        self.emails.queue(
            compose(
                "auth.password_reset",
                account.locale,
                account.email,
                {"name": account.display_name, "minutes": minutes},
                action_url=f"{self.settings.email_link_base_url}reset-password?token={token}",
            )
        )

    async def confirm(self, token: str, new_password: str, client: ClientInfo) -> None:
        await self.limiter.enforce(CONFIRM_PER_IP, subject(client.ip_address))
        now = datetime.now(UTC)
        reset = await self.tokens.usable(hash_token(token), now)
        account = await get_recovery_account(self.session, reset.user_id) if reset else None
        if reset is None or account is None or not account.is_active:
            raise auth_error(AuthError.RESET_TOKEN_INVALID)
        # A refused password leaves the token unused, so the user can try another.
        policy = await self.policies.for_user(self.session, account.id)
        await reset_password(
            self.session, self.settings, account.id, new_password, self.emails, policy=policy
        )
        await self.tokens.discard(account.id)
        await revoke_user_sessions(self.session, account.id, SessionEndReason.PASSWORD_CHANGE, None)
        record_event(self.session, LoginEventType.PASSWORD_RESET, client, user_id=account.id)
        record_security_event(self.session, SecurityEventType.PASSWORD_RESET, user_id=account.id)
        await self.session.commit()
