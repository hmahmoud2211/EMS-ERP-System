"""Organization membership (ARCHITECTURE §8, D-072): which organizations an account belongs to.

An account is a member of an organization while it has a current employee record there or an
active role assignment. `employees` and `access` each register a query of their memberships
(`ModuleRegistry.membership_queries`), so `users` can scope account administration without
importing either. With no query registered, nobody is a member of anything.
"""

import uuid
from collections.abc import Callable, Collection
from dataclasses import dataclass
from typing import Annotated, Any

from fastapi import Depends, Request
from sqlalchemy import ColumnElement, Select, false, or_, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.registries import get_registry
from app.shared.services.placement import PlacementProvider
from app.shared.services.scope import OrgScope

# Rows `(user_id, organization_id)`, with those labels, of every current membership.
type MembershipQuery = Callable[[], Select[Any, Any]]


@dataclass(frozen=True)
class Memberships:
    queries: tuple[MembershipQuery, ...]
    placements: PlacementProvider | None = None

    def _rows(self) -> Any:
        return union_all(*(query() for query in self.queries)).subquery("memberships")

    def members_of(self, organization_id: uuid.UUID, user_column: Any) -> ColumnElement[bool]:
        if not self.queries:
            return false()
        rows = self._rows()
        members = select(rows.c.user_id).where(rows.c.organization_id == organization_id)
        condition: ColumnElement[bool] = user_column.in_(members)
        return condition

    def visible(self, scope: OrgScope, user_column: Any) -> ColumnElement[bool] | None:
        """The accounts a scope covers: every one (`all`), the organization's members, or those
        in reach. None means no filter."""
        if scope.spans_all_organizations:
            return None
        reach = scope.narrow_reach
        if reach is None:
            return self.members_of(scope.organization_id, user_column)
        within = [reach.among_users(user_column)]
        if self.placements is not None:
            within.append(user_column.in_(self.placements.user_ids(scope.organization_id, reach)))
        return or_(*within)

    async def organizations_of(
        self, session: AsyncSession, user_id: uuid.UUID
    ) -> frozenset[uuid.UUID]:
        """Every organization the account belongs to."""
        if not self.queries:
            return frozenset()
        rows = self._rows()
        statement = select(rows.c.organization_id).where(rows.c.user_id == user_id).distinct()
        return frozenset((await session.execute(statement)).scalars())

    async def members_among(
        self, session: AsyncSession, organization_id: uuid.UUID, user_ids: Collection[uuid.UUID]
    ) -> frozenset[uuid.UUID]:
        """The accounts among `user_ids` that belong to the organization."""
        if not self.queries or not user_ids:
            return frozenset()
        rows = self._rows()
        statement = select(rows.c.user_id).where(
            rows.c.organization_id == organization_id, rows.c.user_id.in_(user_ids)
        )
        return frozenset((await session.execute(statement.distinct())).scalars())

    async def member_elsewhere(
        self, session: AsyncSession, user_id: uuid.UUID, organization_id: uuid.UUID
    ) -> bool:
        """Whether the account also belongs to an organization other than this one."""
        if not self.queries:
            return False
        rows = self._rows()
        statement = select(
            select(rows.c.user_id)
            .where(rows.c.user_id == user_id, rows.c.organization_id != organization_id)
            .exists()
        )
        return bool((await session.execute(statement)).scalar_one())


def get_memberships(request: Request) -> Memberships:
    registry = get_registry(request.app)
    return Memberships(tuple(registry.membership_queries), registry.placement_provider)


MembershipsDependency = Annotated[Memberships, Depends(get_memberships)]
