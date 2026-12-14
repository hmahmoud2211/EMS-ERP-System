"""Queries for organizations (companies and legal entities). Repositories never commit.

A caller sees only the active organization, unless their grant has the group-wide `all` scope.
"""

import uuid

from sqlalchemy import Select, exists, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.models import Organization
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope

# Group structures are shallow. The limit only stops a corrupted chain from looping forever.
MAX_GROUP_DEPTH = 50


def visible(scope: OrgScope) -> Select[Organization]:
    statement = select(Organization).options(selectinload(Organization.parent_organization))
    if not scope.spans_all_organizations:
        statement = statement.where(Organization.id == scope.organization_id)
    return statement


async def get(
    session: AsyncSession, scope: OrgScope, organization_id: uuid.UUID
) -> Organization | None:
    statement = (
        visible(scope)
        .where(Organization.id == organization_id)
        .execution_options(populate_existing=True)
    )
    return (await session.execute(statement)).scalar_one_or_none()


async def page(session: AsyncSession, scope: OrgScope, query: ListQuery) -> Page[Organization]:
    return await paginate(session, visible(scope), query)


async def ancestor_ids(session: AsyncSession, organization_id: uuid.UUID) -> list[uuid.UUID]:
    """The organization's parent chain, nearest first, excluding the organization itself."""
    ancestors: list[uuid.UUID] = []
    current: uuid.UUID | None = organization_id
    while current is not None and len(ancestors) < MAX_GROUP_DEPTH:
        statement = select(Organization.parent_organization_id).where(Organization.id == current)
        current = (await session.execute(statement)).scalar_one_or_none()
        if current is not None:
            ancestors.append(current)
    return ancestors


async def has_active_children(session: AsyncSession, organization_id: uuid.UUID) -> bool:
    statement = select(
        exists().where(
            Organization.parent_organization_id == organization_id,
            Organization.status == RecordStatus.ACTIVE,
        )
    )
    return bool((await session.execute(statement)).scalar_one())
