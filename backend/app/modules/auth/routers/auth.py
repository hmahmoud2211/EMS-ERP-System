"""Sign-in, refresh, and logout: `/api/v1/auth` (SECURITY §3.2 to §3.5)."""

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import public_access, require_authenticated
from app.core.resources import Resources
from app.core.security import CurrentPrincipal
from app.modules.auth.routers.common import TAGS, Client
from app.modules.auth.schemas.auth import LoginRequest, LoginResponse, RefreshRequest, TokenResponse
from app.modules.auth.schemas.mfa import MfaChallengeResponse
from app.modules.auth.services.challenges import ChallengeIssued
from app.modules.auth.services.issuing import SignedIn
from app.modules.auth.services.login import LoginService
from app.modules.auth.services.refresh import RefreshService
from app.modules.auth.services.sessions import SessionService
from app.shared.services.account_policy import AccountPoliciesDependency
from app.shared.services.configuration import ConfigurationDependency
from app.shared.services.rate_limit import Limiter

router = APIRouter(prefix="/auth", tags=TAGS, responses=error_responses(429, 503))
PUBLIC = [Depends(public_access)]


@router.post("/login", name="auth_create_session", dependencies=PUBLIC)
async def login(
    payload: LoginRequest,
    session: DbSession,
    *,
    resources: Resources,
    limiter: Limiter,
    client: Client,
    policies: AccountPoliciesDependency,
    configuration: ConfigurationDependency,
) -> LoginResponse | MfaChallengeResponse:
    """`identifier` is an email address or an employee code.

    Every failure is `401 invalid_credentials`. A suspended account is `403 account_suspended`,
    and only after the right password. With MFA on, the answer is a challenge
    (`mfa_required: true`) for `POST /auth/mfa/verify` instead of tokens.
    """
    service = LoginService(
        session, resources.settings, limiter, policies=policies, configuration=configuration
    )
    outcome = await service.login(payload, client)
    if isinstance(outcome, ChallengeIssued):
        return MfaChallengeResponse(
            challenge_token=outcome.challenge_token, expires_in=outcome.expires_in
        )
    return login_response(outcome)


def login_response(signed_in: SignedIn) -> LoginResponse:
    tokens = signed_in.tokens
    return LoginResponse(
        access_token=tokens.access_token,
        expires_in=tokens.expires_in,
        refresh_token=tokens.refresh_token,
        session_id=tokens.session_id,
        user=signed_in.user,
        password_change_required=signed_in.password_change_required,
    )


@router.post("/refresh", name="auth_refresh_token", dependencies=PUBLIC)
async def refresh_token(
    payload: RefreshRequest,
    session: DbSession,
    resources: Resources,
    limiter: Limiter,
    client: Client,
) -> TokenResponse:
    """Exchanges a refresh token for new tokens. Send one refresh at a time (SECURITY §3.4)."""
    service = RefreshService(session, resources.settings, limiter)
    tokens = await service.refresh(payload.refresh_token, client)
    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=tokens.expires_in,
        refresh_token=tokens.refresh_token,
        session_id=tokens.session_id,
    )


@router.post(
    "/logout",
    name="auth_end_current_session",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_authenticated)],
)
async def logout(session: DbSession, principal: CurrentPrincipal, client: Client) -> None:
    """Ends the current session. The app then wipes its local data (SECURITY §15)."""
    await SessionService(session, principal).logout(client)
