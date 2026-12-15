"""Password reset and email verification: `/api/v1/auth/...` and `/api/v1/me/...` (SECURITY §3.6).

Links in the emails open the app (`EMAIL_LINK_BASE_URL`), which sends the token to the confirm
route.
"""

from fastapi import APIRouter, Depends, Response, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import public_access, require_authenticated
from app.core.resources import Resources
from app.core.security import CurrentPrincipal
from app.modules.auth.routers.common import TAGS, Client
from app.modules.auth.schemas.recovery import (
    EmailVerificationConfirm,
    PasswordResetConfirm,
    PasswordResetRequest,
)
from app.modules.auth.services.recovery import PasswordResetService
from app.modules.auth.services.verification import EmailVerificationService
from app.shared.services.account_policy import AccountPoliciesDependency
from app.shared.services.configuration import ConfigurationDependency
from app.shared.services.email import Emails
from app.shared.services.rate_limit import Limiter

router = APIRouter(tags=TAGS, responses=error_responses(429, 503))
PUBLIC = [Depends(public_access)]


@router.post(
    "/auth/password-reset/request",
    name="auth_request_password_reset",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    dependencies=PUBLIC,
)
async def request_password_reset(
    payload: PasswordResetRequest,
    *,
    session: DbSession,
    resources: Resources,
    limiter: Limiter,
    emails: Emails,
    client: Client,
    configuration: ConfigurationDependency,
) -> Response:
    """Emails a reset link to the account, if it exists and is active.

    The answer is the same either way, so it reveals nothing about the account.
    """
    service = PasswordResetService(
        session, resources.settings, limiter, emails, configuration=configuration
    )
    await service.request(payload.identifier, client)
    return Response(status_code=status.HTTP_202_ACCEPTED)


@router.post(
    "/auth/password-reset/confirm",
    name="auth_confirm_password_reset",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=PUBLIC,
    responses=error_responses(400, 422),
)
async def confirm_password_reset(
    payload: PasswordResetConfirm,
    *,
    session: DbSession,
    resources: Resources,
    limiter: Limiter,
    emails: Emails,
    client: Client,
    policies: AccountPoliciesDependency,
) -> None:
    """Sets the new password and signs out every device. The user then signs in again."""
    service = PasswordResetService(session, resources.settings, limiter, emails, policies=policies)
    await service.confirm(payload.token, payload.new_password, client)


@router.post(
    "/me/email-verification",
    name="auth_request_email_verification",
    status_code=status.HTTP_202_ACCEPTED,
    response_class=Response,
    dependencies=[Depends(require_authenticated)],
    responses=error_responses(409),
)
async def request_email_verification(
    session: DbSession,
    resources: Resources,
    limiter: Limiter,
    emails: Emails,
    principal: CurrentPrincipal,
) -> Response:
    """Emails a verification link to the account's current address."""
    service = EmailVerificationService(session, resources.settings, limiter)
    await service.request(principal.user_id, emails)
    return Response(status_code=status.HTTP_202_ACCEPTED)


@router.post(
    "/auth/email-verification/confirm",
    name="auth_confirm_email_verification",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=PUBLIC,
    responses=error_responses(400),
)
async def confirm_email_verification(
    payload: EmailVerificationConfirm,
    session: DbSession,
    resources: Resources,
    limiter: Limiter,
    client: Client,
) -> None:
    """Marks the address verified. It works without signing in, from any device."""
    service = EmailVerificationService(session, resources.settings, limiter)
    await service.confirm(payload.token, client)
