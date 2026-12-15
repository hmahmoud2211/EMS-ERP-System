"""Signing in with an email address or an employee code (SECURITY §3.1, §3.2).

Every failure answers `401 invalid_credentials`, whether the account is unknown, the password is
wrong, or the account is locked; `users` makes them take the same time. A suspended account is
reported only after the right password. Every attempt is written to the login history.

With MFA on, the right password returns a challenge instead of tokens; `challenges` finishes it.
"""

from datetime import UTC, datetime
from typing import Final, NoReturn

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AppError, ErrorCode
from app.modules.auth.enums import LoginEventType
from app.modules.auth.schemas.auth import LoginRequest
from app.modules.auth.services.challenges import LOGIN_PER_IP, ChallengeIssued, issue_challenge
from app.modules.auth.services.events import ClientInfo, record_event
from app.modules.auth.services.identifiers import account_id_for, normalize_identifier
from app.modules.auth.services.issuing import SignedIn, issue_tokens, open_session
from app.modules.users.interface import (
    SignInOutcome,
    SignInResult,
    check_password,
    get_user_summary,
)
from app.shared.models.audit import SecurityEventType
from app.shared.services.account_policy import AccountPolicies
from app.shared.services.audit import record_security_event
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.rate_limit import RateLimit, RateLimiter, subject

PER_IDENTIFIER: Final = RateLimit("auth_login.identifier", limit=5, window_seconds=60)
PER_IP: Final = LOGIN_PER_IP


class LoginService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        limiter: RateLimiter,
        *,
        policies: AccountPolicies | None = None,
        configuration: ConfigurationSource | None = None,
    ) -> None:
        self.session = session
        self.settings = settings
        self.limiter = limiter
        self.policies = policies or AccountPolicies()
        self.configuration = configuration

    async def login(self, payload: LoginRequest, client: ClientInfo) -> SignedIn | ChallengeIssued:
        identifier = normalize_identifier(payload.identifier)
        await self.limiter.enforce(PER_IP, subject(client.ip_address))
        await self.limiter.enforce(PER_IDENTIFIER, subject(identifier))
        user_id = await account_id_for(self.session, identifier, self.configuration)
        policy = await self.policies.for_user(self.session, user_id)
        result = await check_password(
            self.session, self.settings, user_id, payload.password, policy=policy
        )
        signed_in_id = result.user_id
        if result.outcome is not SignInOutcome.OK or signed_in_id is None:
            await self._refuse(result, identifier, client, payload)
        now = datetime.now(UTC)
        if result.mfa_required:
            return await self._challenge(result, identifier, client, payload, now=now)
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
        return SignedIn(tokens, user, result.password_change_required)

    async def _challenge(
        self,
        result: SignInResult,
        identifier: str,
        client: ClientInfo,
        payload: LoginRequest,
        *,
        now: datetime,
    ) -> ChallengeIssued:
        user_id = result.user_id
        if user_id is None:
            raise AppError(ErrorCode.INVALID_CREDENTIALS)
        issued = await issue_challenge(
            self.session,
            user_id,
            now,
            device_id=payload.device_id,
            device_name=payload.device_name,
            password_change_required=result.password_change_required,
        )
        record_event(
            self.session,
            LoginEventType.MFA_REQUIRED,
            client,
            user_id=user_id,
            identifier=identifier,
            device_id=payload.device_id,
        )
        await self.session.commit()
        return issued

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
            record_security_event(
                self.session, SecurityEventType.ACCOUNT_LOCKED, user_id=result.user_id
            )
        await self.session.commit()
        if result.outcome is SignInOutcome.SUSPENDED:
            raise AppError(ErrorCode.ACCOUNT_SUSPENDED)
        raise AppError(ErrorCode.INVALID_CREDENTIALS)
