"""The login history: `/api/v1/login-events` (SECURITY §3.2). Read-only, newest first."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.modules.audit.repositories.specs import LOGIN_EVENT_SPEC
from app.modules.audit.routers.common import TAGS, CanViewLoginHistory
from app.modules.audit.schemas.events import LoginEventRead
from app.modules.audit.services.viewers import login_history
from app.shared.schemas.pagination import ListResponse
from app.shared.services.membership import MembershipsDependency
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/login-events", tags=TAGS)
list_query = ListQueryDependency(LOGIN_EVENT_SPEC)


@router.get("", name="audit_list_login_events", openapi_extra=list_query.openapi_extra)
async def list_login_events(
    session: DbSession,
    access: CanViewLoginHistory,
    memberships: MembershipsDependency,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[LoginEventRead]:
    """Sign-ins, failures, logouts, and token events of the organization's members. Attempts
    that matched no account need `all`."""
    page = await login_history(session, access, memberships).page(query)
    return ListResponse[LoginEventRead].from_page(page, LoginEventRead)


@router.get("/{event_id}", name="audit_get_login_event")
async def get_login_event(
    event_id: uuid.UUID,
    session: DbSession,
    access: CanViewLoginHistory,
    memberships: MembershipsDependency,
) -> LoginEventRead:
    event = await login_history(session, access, memberships).get(event_id)
    return LoginEventRead.model_validate(event)
