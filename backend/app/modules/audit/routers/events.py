"""The audit trail: `/api/v1/audit-events` (SECURITY §13). Read-only, newest first."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.modules.audit.repositories.specs import AUDIT_EVENT_SPEC
from app.modules.audit.routers.common import TAGS, CanViewTrail
from app.modules.audit.schemas.events import (
    AuditEventListItem,
    AuditEventRead,
    ChainCheckRead,
    ChainVerification,
)
from app.modules.audit.services.verification import organization_of
from app.modules.audit.services.viewers import AuditTrail
from app.shared.schemas.pagination import ListResponse
from app.shared.services.membership import MembershipsDependency
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/audit-events", tags=TAGS)
list_query = ListQueryDependency(AUDIT_EVENT_SPEC)


@router.get("", name="audit_list_audit_events", openapi_extra=list_query.openapi_extra)
async def list_audit_events(
    session: DbSession,
    access: CanViewTrail,
    memberships: MembershipsDependency,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[AuditEventListItem]:
    """The active organization's events, and the account events of its members. `all` shows
    every organization's. A narrow grant shows what the accounts in its reach did."""
    page = await AuditTrail(session, access, memberships).page(query)
    return ListResponse[AuditEventListItem].from_page(page, AuditEventListItem)


@router.post("/actions/verify-chain", name="audit_verify_chain")
async def verify_chain(
    session: DbSession, access: CanViewTrail, memberships: MembershipsDependency
) -> ChainVerification:
    """Recomputes the organization's hash chain (every chain with `all`). Needs an
    organization-wide grant. A break is recorded as a critical security event."""
    checks = await AuditTrail(session, access, memberships).verify()
    chains = [
        ChainCheckRead(
            chain_id=check.chain_id,
            organization_id=organization_of(check.chain_id),
            events=check.events,
            intact=check.intact,
            broken_at=check.broken_at,
        )
        for check in checks
    ]
    return ChainVerification(intact=all(check.intact for check in chains), chains=chains)


@router.get("/{event_id}", name="audit_get_audit_event")
async def get_audit_event(
    event_id: uuid.UUID,
    session: DbSession,
    access: CanViewTrail,
    memberships: MembershipsDependency,
) -> AuditEventRead:
    event = await AuditTrail(session, access, memberships).get(event_id)
    return AuditEventRead.model_validate(event)
