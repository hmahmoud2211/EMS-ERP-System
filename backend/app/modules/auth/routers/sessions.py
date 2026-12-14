"""The signed-in user's sessions: `/api/v1/me/sessions` (SECURITY §3.5)."""

import uuid

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.core.permissions import require_authenticated, require_recent_authentication
from app.core.security import CurrentPrincipal
from app.modules.auth.routers.common import TAGS, Client
from app.modules.auth.schemas.auth import SessionList
from app.modules.auth.services.sessions import SessionService

router = APIRouter(prefix="/me/sessions", tags=TAGS, dependencies=[Depends(require_authenticated)])


@router.get("", name="auth_list_sessions")
async def list_sessions(session: DbSession, principal: CurrentPrincipal) -> SessionList:
    """Every live session of the user, most recently used first, marking the current one."""
    return SessionList(items=await SessionService(session, principal).live())


@router.post(
    "/actions/end-others",
    name="auth_end_other_sessions",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_recent_authentication)],
)
async def end_other_sessions(session: DbSession, principal: CurrentPrincipal) -> None:
    """Signs out every other device. Needs step-up (PERMISSIONS §9)."""
    await SessionService(session, principal).end_others()


@router.delete("/{session_id}", name="auth_end_session", status_code=status.HTTP_204_NO_CONTENT)
async def end_session(
    session_id: uuid.UUID, session: DbSession, principal: CurrentPrincipal, client: Client
) -> None:
    """Signs a device out. Ending the current session works like logout."""
    await SessionService(session, principal).end(session_id, client)
