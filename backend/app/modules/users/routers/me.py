"""The signed-in user's own account: `/api/v1/me` (API_CONVENTIONS §2)."""

from typing import Final

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.idempotency import idempotency_unsupported
from app.core.permissions import require_authenticated
from app.core.security import CurrentPrincipal, Sessions
from app.modules.users.routers.common import CONFLICT_RESPONSES, TAGS, PasswordHasher
from app.modules.users.schemas.me import MeRead, MeUpdate, PasswordChangeRequest
from app.modules.users.services.me import MeService
from app.shared.services.account_policy import AccountPoliciesDependency
from app.shared.services.email import Emails
from app.shared.services.rate_limit import Limiter, RateLimit, subject

# A stolen access token must not become a way to guess the password (API_CONVENTIONS §18).
PASSWORD_CHANGE_LIMIT: Final = RateLimit("me_password", limit=5, window_seconds=900)

router = APIRouter(prefix="/me", tags=TAGS, dependencies=[Depends(require_authenticated)])


@router.get("", name="users_get_me")
async def get_me(session: DbSession, principal: CurrentPrincipal) -> MeRead:
    """The account of the signed-in user. Allowed while a password change is required."""
    return MeRead.model_validate(await MeService(session, principal).get())


@router.patch("", name="users_update_me", responses=CONFLICT_RESPONSES)
async def update_me(payload: MeUpdate, session: DbSession, principal: CurrentPrincipal) -> MeRead:
    """The user's phone and preferences: language, time zone, and theme. Null clears one."""
    return MeRead.model_validate(await MeService(session, principal).update(payload))


@router.post(
    "/password",
    name="users_change_password",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(idempotency_unsupported)],
)
async def change_password(
    payload: PasswordChangeRequest,
    session: DbSession,
    principal: CurrentPrincipal,
    *,
    passwords: PasswordHasher,
    sessions: Sessions,
    limiter: Limiter,
    emails: Emails,
    policies: AccountPoliciesDependency,
) -> None:
    """Needs the current password. Ends every other session and emails the user (SECURITY §3.5)."""
    await limiter.enforce(PASSWORD_CHANGE_LIMIT, subject(principal.user_id))
    await MeService(session, principal).change_password(
        payload, passwords, sessions, emails, policies
    )
