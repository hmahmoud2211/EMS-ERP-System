"""The audit viewers: the trail, security events, and the login history (SECURITY §13, §14).

Viewing accepts any grant of the permission; the visibility rules narrow what it shows.
Verifying the hash chains needs an organization-wide grant, and `all` to verify every chain.
"""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.audit.repositories.records import RecordRepository, Viewed
from app.modules.audit.services.visibility import login_filter, security_filter, trail_filter
from app.modules.auth.interface import LoginEvent
from app.shared.models.audit import (
    DEPLOYMENT_CHAIN,
    AuditEvent,
    SecurityEvent,
    SecurityEventType,
)
from app.shared.services.audit import record_security_event
from app.shared.services.audit.chain import ChainCheck, chain_ids, verify_chain
from app.shared.services.membership import Memberships
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import found, organization_wide_scope, record_scope

# Shown by the detail only: the list stays light.
TRAIL_DETAIL_ONLY: Final = (
    AuditEvent.changes,
    AuditEvent.details,
    AuditEvent.user_agent,
    AuditEvent.ip_address,
    AuditEvent.prev_hash,
    AuditEvent.hash,
)


class Viewer[ModelT: Viewed]:
    def __init__(self, repository: RecordRepository[ModelT]) -> None:
        self.repository = repository

    async def page(self, query: ListQuery) -> Page[ModelT]:
        return await self.repository.page(query)

    async def get(self, record_id: uuid.UUID) -> ModelT:
        return found(await self.repository.get(record_id))


def security_events(
    session: AsyncSession, access: AccessContext, memberships: Memberships
) -> Viewer[SecurityEvent]:
    visible = security_filter(record_scope(access), memberships)
    return Viewer(RecordRepository(session, SecurityEvent, visible))


def login_history(
    session: AsyncSession, access: AccessContext, memberships: Memberships
) -> Viewer[LoginEvent]:
    visible = login_filter(record_scope(access), memberships)
    return Viewer(RecordRepository(session, LoginEvent, visible))


class AuditTrail(Viewer[AuditEvent]):
    def __init__(
        self, session: AsyncSession, access: AccessContext, memberships: Memberships
    ) -> None:
        visible = trail_filter(record_scope(access), memberships)
        repository = RecordRepository(session, AuditEvent, visible, list_deferred=TRAIL_DETAIL_ONLY)
        super().__init__(repository)
        self.session = session
        self.access = access

    async def verify(self) -> list[ChainCheck]:
        """Recomputes the active organization's chain, or every chain with `all`. A broken chain
        is a critical security event."""
        scope = organization_wide_scope(self.access)
        if scope.spans_all_organizations:
            chains = await chain_ids(self.session)
        else:
            chains = [scope.organization_id]
        checks = [await verify_chain(self.session, chain_id) for chain_id in chains]
        broken = [check for check in checks if not check.intact]
        for check in broken:
            record_security_event(
                self.session,
                SecurityEventType.HASH_CHAIN_BREAK,
                user_id=None,
                organization_id=organization_of(check.chain_id),
                details={"chain_id": check.chain_id, "broken_at": check.broken_at},
            )
        if broken:
            await self.session.commit()
        return checks


def organization_of(chain_id: uuid.UUID) -> uuid.UUID | None:
    return None if chain_id == DEPLOYMENT_CHAIN else chain_id
