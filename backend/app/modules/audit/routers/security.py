"""Security events: `/api/v1/security-events` (SECURITY §14). Read-only, newest first."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.modules.audit.repositories.specs import SECURITY_EVENT_SPEC
from app.modules.audit.routers.common import TAGS, CanViewSecurityEvents
from app.modules.audit.schemas.events import SecurityEventRead
from app.modules.audit.services.viewers import security_events
from app.shared.schemas.pagination import ListResponse
from app.shared.services.membership import MembershipsDependency
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/security-events", tags=TAGS)
list_query = ListQueryDependency(SECURITY_EVENT_SPEC)


@router.get("", name="audit_list_security_events", openapi_extra=list_query.openapi_extra)
async def list_security_events(
    session: DbSession,
    access: CanViewSecurityEvents,
    memberships: MembershipsDependency,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[SecurityEventRead]:
    """The active organization's events, and the account events of its members."""
    page = await security_events(session, access, memberships).page(query)
    return ListResponse[SecurityEventRead].from_page(page, SecurityEventRead)


@router.get("/{event_id}", name="audit_get_security_event")
async def get_security_event(
    event_id: uuid.UUID,
    session: DbSession,
    access: CanViewSecurityEvents,
    memberships: MembershipsDependency,
) -> SecurityEventRead:
    event = await security_events(session, access, memberships).get(event_id)
    return SecurityEventRead.model_validate(event)
