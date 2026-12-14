"""Account actions: `POST /api/v1/users/{user_id}/actions/<action>` (API_CONVENTIONS §2)."""

import uuid

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.permissions import require_recent_authentication
from app.core.security import Sessions
from app.modules.users.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanResetMfa,
    CanRevokeSessions,
    CanSuspend,
    CanUnlock,
)
from app.modules.users.schemas.users import SuspendUserRequest, UserRead
from app.modules.users.services.accounts import UserAdminService
from app.shared.schemas.base import ActionRequest
from app.shared.services.email import Emails

router = APIRouter(prefix="/users/{user_id}/actions", tags=TAGS)


@router.post("/suspend", name="users_suspend_user", responses=CONFLICT_RESPONSES)
async def suspend_user(
    user_id: uuid.UUID,
    payload: SuspendUserRequest,
    session: DbSession,
    access: CanSuspend,
    sessions: Sessions,
) -> UserRead:
    """Active -> suspended. Ends every session; sign-in and refresh answer `account_suspended`."""
    user = await UserAdminService(session, access).suspend(user_id, payload, sessions)
    return UserRead.model_validate(user)


@router.post("/reactivate", name="users_reactivate_user", responses=CONFLICT_RESPONSES)
async def reactivate_user(
    user_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanSuspend
) -> UserRead:
    """Suspended -> active."""
    user = await UserAdminService(session, access).reactivate(user_id, payload.version)
    return UserRead.model_validate(user)


@router.post("/unlock", name="users_unlock_user", responses=CONFLICT_RESPONSES)
async def unlock_user(
    user_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanUnlock
) -> UserRead:
    """Clears a temporary sign-in lock, or a backoff, before it ends by itself."""
    user = await UserAdminService(session, access).unlock(user_id, payload.version)
    return UserRead.model_validate(user)


@router.post(
    "/revoke-sessions",
    name="users_revoke_sessions",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def revoke_sessions(
    user_id: uuid.UUID, session: DbSession, access: CanRevokeSessions, sessions: Sessions
) -> None:
    """Ends every session of the user, for example after a lost phone."""
    await UserAdminService(session, access).revoke_sessions(user_id, sessions)


@router.post(
    "/reset-mfa",
    name="users_reset_mfa",
    responses=CONFLICT_RESPONSES,
    dependencies=[Depends(require_recent_authentication)],
)
async def reset_mfa(
    user_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanResetMfa,
    *,
    sessions: Sessions,
    emails: Emails,
) -> UserRead:
    """Turns MFA off, for a user who lost their phone and codes. Ends every session. Step-up."""
    service = UserAdminService(session, access)
    return UserRead.model_validate(
        await service.reset_mfa(user_id, payload.version, sessions, emails)
    )
