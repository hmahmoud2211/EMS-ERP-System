"""Deleting what a test committed for real, for races that need several connections.

The audit trail stays: it is append-only.
"""

import uuid
from collections.abc import Collection

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.modules.organizations.interface import Organization
from app.modules.users.interface import User
from app.shared.models.base import Base

APPEND_ONLY = frozenset({"audit_events", "security_events"})


async def purge(
    sessions: async_sessionmaker[AsyncSession],
    organization_id: uuid.UUID,
    users: Collection[uuid.UUID],
) -> None:
    """Deletes the organization with its records, and the accounts."""
    async with sessions() as session:
        # The org's roles' grants carry no organization_id: the schema, not `access`, finds them.
        roles, grants = Base.metadata.tables["roles"], Base.metadata.tables["role_permissions"]
        mine = select(roles.c.id).where(roles.c.organization_id == organization_id)
        await session.execute(delete(grants).where(grants.c.role_id.in_(mine)))
        for table in reversed(Base.metadata.sorted_tables):
            if "organization_id" in table.c and table.name not in APPEND_ONLY:
                await session.execute(
                    delete(table).where(table.c.organization_id == organization_id)
                )
        await session.execute(delete(Organization).where(Organization.id == organization_id))
        await session.execute(delete(User).where(User.id.in_(users)))
        await session.commit()
