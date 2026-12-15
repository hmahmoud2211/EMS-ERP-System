"""MFA at sign-in and step-up re-authentication: `/api/v1/auth/...` (SECURITY §3.2, §3.7)."""

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.idempotency import idempotency_unsupported
from app.core.permissions import public_access, require_authenticated
from app.core.resources import Resources
from app.core.security import CurrentPrincipal
from app.modules.auth.routers.auth import login_response
from app.modules.auth.routers.common import TAGS, Client
from app.modules.auth.schemas.auth import LoginResponse
from app.modules.auth.schemas.mfa import (
    MfaVerifyRequest,
    ReauthenticateRequest,
    ReauthenticationResponse,
)
from app.modules.auth.services.challenges import MfaVerifyService
from app.modules.auth.services.reauthentication import ReauthenticationService
from app.shared.services.account_policy import AccountPoliciesDependency
from app.shared.services.email import Emails
from app.shared.services.rate_limit import Limiter
from app.shared.services.records import ensure_named

router = APIRouter(prefix="/auth", tags=TAGS, responses=error_responses(429, 503))


@router.post("/mfa/verify", name="auth_verify_mfa", dependencies=[Depends(public_access)])
async def verify_mfa(
    payload: MfaVerifyRequest,
    session: DbSession,
    resources: Resources,
    *,
    limiter: Limiter,
    emails: Emails,
    client: Client,
) -> LoginResponse:
    """Finishes signing in with a TOTP code or a recovery code.

    A wrong code is `401 invalid_credentials`. After 5 wrong codes, or after 5 minutes, the
    challenge is `401 auth.mfa_challenge_invalid`: sign in with the password again.
    """
    service = MfaVerifyService(session, resources.settings, limiter, emails)
    signed_in = await service.verify(payload.challenge_token, payload.code, client)
    return login_response(signed_in)


@router.post(
    "/reauthenticate",
    name="auth_confirm_identity",
    # The body carries a password or a code (D-087).
    dependencies=[Depends(require_authenticated), Depends(idempotency_unsupported)],
)
async def reauthenticate(
    payload: ReauthenticateRequest,
    session: DbSession,
    *,
    resources: Resources,
    limiter: Limiter,
    principal: CurrentPrincipal,
    policies: AccountPoliciesDependency,
) -> ReauthenticationResponse:
    """Step-up: the password or a TOTP code allows sensitive actions for a few minutes."""
    ensure_named(payload.model_dump(), "password", "code")
    service = ReauthenticationService(session, resources.settings, limiter, policies=policies)
    valid_for = await service.reauthenticate(principal, payload.password, payload.code)
    return ReauthenticationResponse(valid_for=valid_for)
