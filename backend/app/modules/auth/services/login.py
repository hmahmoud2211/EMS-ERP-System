"""Signing in with an email address or an employee code (SECURITY §3.1, §3.2).

Every failure answers `401 invalid_credentials`, whether the account is unknown, the password is
wrong, or the account is locked; `users` makes them take the same time. A suspended account is
reported only after the right password. Every attempt is written to the login history.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final, NoReturn

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ErrorCode
from app.modules.auth.enums import LoginEventType
from app.modules.auth.schemas.auth import LoginRequest
from app.modules.auth.services.events import ClientInfo, record_event
from app.modules.auth.services.issuing import IssuedTokens, issue_tokens, open_session
from app.modules.employees.interface import login_user_id
from app.modules.users.interface import (
    SignInOutcome,
    SignInResult,
    UserSummary,
    check_password,
    find_user_id_by_email,
    get_user_summary,
)
from app.shared.services.rate_limit import RateLimit, RateLimiter, subject

PER_IDENTIFIER: Final = RateLimit("auth_login.identifier", limit=5, window_seconds=60)
PER_IP: Final = RateLimit("auth_login.ip", limit=20, window_seconds=60)


@dataclass(frozen=True)
class SignedIn:
    tokens: IssuedTokens
    result: SignInResult
    user: UserSummary


def normalize_identifier(identifier: str) -> str:
    """Emails in lower case, employee codes in upper case (A-010)."""
    value = identifier.strip()
    return value.lower() if "@" in value else value.upper()


class LoginService:
    def __init__(self, session: AsyncSession, settings: Settings, limiter: RateLimiter) -> None:
        self.session = session
        self.settings = settings
        self.limiter = limiter

    async def login(self, payload: LoginRequest, client: ClientInfo) -> SignedIn:
        identifier = normalize_identifier(payload.identifier)
        await self.limiter.enforce(PER_IP, subject(client.ip_address))
        await self.limiter.enforce(PER_IDENTIFIER, subject(identifier))
        if "@" in identifier:
            user_id = await find_user_id_by_email(self.session, identifier)
        else:
            user_id = await login_user_id(self.session, identifier)
        result = await check_password(self.session, self.settings, user_id, payload.password)
        signed_in_id = result.user_id
        if result.outcome is not SignInOutcome.OK or signed_in_id is None:
            await self._refuse(result, identifier, client, payload)
        now = datetime.now(UTC)
        auth_session = open_session(
            self.session,
            signed_in_id,
            client,
            now,
            device_id=payload.device_id,
            device_name=payload.device_name,
        )
        tokens = issue_tokens(self.session, self.settings, auth_session, now)
        await self.session.flush()
        record_event(
            self.session,
            LoginEventType.LOGIN_SUCCESS,
            client,
            user_id=signed_in_id,
            session_id=auth_session.id,
            identifier=identifier,
            device_id=payload.device_id,
        )
        await self.session.commit()
        user = await get_user_summary(self.session, signed_in_id)
        if user is None:
            raise AppError(ErrorCode.INVALID_CREDENTIALS)
        return SignedIn(tokens, result, user)

    async def _refuse(
        self, result: SignInResult, identifier: str, client: ClientInfo, payload: LoginRequest
    ) -> NoReturn:
        record_event(
            self.session,
            LoginEventType.LOGIN_FAILURE,
            client,
            user_id=result.user_id,
            identifier=identifier,
            failure_reason=result.failure_reason,
            device_id=payload.device_id,
        )
        if result.locked_now:
            record_event(self.session, LoginEventType.LOCKED, client, user_id=result.user_id)
        await self.session.commit()
        if result.outcome is SignInOutcome.SUSPENDED:
            raise AppError(ErrorCode.ACCOUNT_SUSPENDED)
        raise AppError(ErrorCode.INVALID_CREDENTIALS)
