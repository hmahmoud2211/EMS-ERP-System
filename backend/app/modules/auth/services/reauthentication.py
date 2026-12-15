"""Step-up: proving who you are again, for sensitive actions (SECURITY §3.7, PERMISSIONS §9).

The password, or a TOTP code when MFA is on, marks the current session as just authenticated.
Routes that need step-up accept it for `AUTH_STEP_UP_MINUTES`. A wrong password counts toward the
account's lockout like a sign-in; a TOTP code is never accepted twice.
"""

from datetime import UTC, datetime
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.security import Principal
from app.modules.auth.repositories.sessions import SessionRepository
from app.modules.users.interface import SignInOutcome, check_password, verify_second_factor
from app.shared.services.account_policy import AccountPolicies
from app.shared.services.rate_limit import RateLimit, RateLimiter, subject

PER_USER: Final = RateLimit("auth_reauthenticate.user", limit=10, window_seconds=900)


class ReauthenticationService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        limiter: RateLimiter,
        *,
        policies: AccountPolicies | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.limiter = limiter
        self.policies = policies or AccountPolicies()

    async def reauthenticate(
        self, principal: Principal, password: str | None, code: str | None
    ) -> int:
        """Returns how many seconds the step-up lasts."""
        if principal.session_id is None:
            raise AppError(ErrorCode.AUTHENTICATION_REQUIRED)
        await self.limiter.enforce(PER_USER, subject(principal.user_id))
        user_id = principal.user_id
        if password is not None:
            policy = await self.policies.for_user(self.session, user_id)
            result = await check_password(
                self.session, self.settings, user_id, password, policy=policy
            )
            accepted, field = result.outcome is SignInOutcome.OK, "password"
        else:
            check = await verify_second_factor(
                self.session, self.settings, user_id, code or "", allow_recovery_code=False
            )
            accepted, field = check.ok, "code"
        if not accepted:
            await self.session.commit()  # Keeps the failure count and the used TOTP step.
            detail = field_detail(field, FieldErrorCode.INCORRECT)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
        await SessionRepository(self.session).mark_authenticated(
            principal.session_id, datetime.now(UTC)
        )
        await self.session.commit()
        return self.settings.auth_step_up_minutes * 60
