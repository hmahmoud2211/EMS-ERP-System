"""The signed-in user's MFA: `/api/v1/me/mfa` (SECURITY §3.7).

Responses that carry a secret or recovery codes are marked `Cache-Control: no-store`.
"""

from typing import Final

from fastapi import APIRouter, Depends, Response, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.idempotency import idempotency_unsupported
from app.core.permissions import require_authenticated, require_recent_authentication
from app.core.resources import Resources
from app.core.security import CurrentPrincipal
from app.modules.users.routers.common import TAGS, PasswordHasher
from app.modules.users.schemas.mfa import (
    MfaStatusRead,
    RecoveryCodesRead,
    TotpConfirmRequest,
    TotpEnrollmentRead,
    TotpEnrollmentRequest,
)
from app.modules.users.services.mfa import MfaService
from app.shared.services.email import Emails
from app.shared.services.rate_limit import Limiter, RateLimit, subject

# Enrolling checks the password and a code: both must not become a way to guess them.
ENROLLMENT_LIMIT: Final = RateLimit("me_mfa", limit=10, window_seconds=900)
STEP_UP = [Depends(require_recent_authentication)]
# Each of these answers with a TOTP secret or recovery codes, which must never be stored (D-087).
NO_KEY = [Depends(idempotency_unsupported)]

router = APIRouter(
    prefix="/me/mfa",
    tags=TAGS,
    dependencies=[Depends(require_authenticated)],
    responses=error_responses(409),
)


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


@router.get("", name="users_get_mfa")
async def get_mfa(
    session: DbSession, principal: CurrentPrincipal, resources: Resources
) -> MfaStatusRead:
    status_ = await MfaService(session, principal, resources.settings).status()
    return MfaStatusRead.model_validate(status_)


@router.post("/totp", name="users_start_totp_enrollment", dependencies=NO_KEY)
async def start_totp_enrollment(
    payload: TotpEnrollmentRequest,
    response: Response,
    session: DbSession,
    principal: CurrentPrincipal,
    *,
    resources: Resources,
    passwords: PasswordHasher,
    limiter: Limiter,
) -> TotpEnrollmentRead:
    """Needs the current password. Starting again replaces an unconfirmed enrollment."""
    await limiter.enforce(ENROLLMENT_LIMIT, subject(principal.user_id))
    service = MfaService(session, principal, resources.settings)
    enrollment = await service.start_totp(payload.current_password, passwords)
    _no_store(response)
    return TotpEnrollmentRead.model_validate(enrollment)


@router.post("/totp/confirm", name="users_confirm_totp_enrollment", dependencies=NO_KEY)
async def confirm_totp_enrollment(
    payload: TotpConfirmRequest,
    response: Response,
    session: DbSession,
    principal: CurrentPrincipal,
    *,
    resources: Resources,
    limiter: Limiter,
    emails: Emails,
) -> RecoveryCodesRead:
    """The first code from the app turns MFA on. Returns the recovery codes, shown only now."""
    await limiter.enforce(ENROLLMENT_LIMIT, subject(principal.user_id))
    service = MfaService(session, principal, resources.settings)
    codes = await service.confirm_totp(payload.code, emails)
    _no_store(response)
    return RecoveryCodesRead(recovery_codes=codes)


@router.post("/recovery-codes", name="users_replace_recovery_codes", dependencies=STEP_UP + NO_KEY)
async def replace_recovery_codes(
    response: Response,
    session: DbSession,
    principal: CurrentPrincipal,
    resources: Resources,
    emails: Emails,
) -> RecoveryCodesRead:
    """New recovery codes; the old ones stop working. Needs step-up."""
    service = MfaService(session, principal, resources.settings)
    codes = await service.new_recovery_codes(emails)
    _no_store(response)
    return RecoveryCodesRead(recovery_codes=codes)


@router.delete(
    "", name="users_disable_mfa", status_code=status.HTTP_204_NO_CONTENT, dependencies=STEP_UP
)
async def disable_mfa(
    session: DbSession, principal: CurrentPrincipal, resources: Resources, emails: Emails
) -> None:
    """Turns MFA off and deletes the recovery codes. Needs step-up."""
    await MfaService(session, principal, resources.settings).disable(emails)
