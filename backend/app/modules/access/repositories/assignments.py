"""Queries for role assignments. Repositories never commit (Rule §11).

`active()` is the one definition of a live assignment: not revoked, and today (UTC) within its
validity dates. The resolver, the membership query, and the services all use it.
"""

import uuid
from typing import Any

from sqlalchemy import ColumnElement, Date, Select, and_, cast, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.access.models import Role, RoleAssignment
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope

UTC_TODAY = cast(func.timezone("UTC", func.now()), Date)


def active() -> ColumnElement[bool]:
    return and_(
        RoleAssignment.revoked_at.is_(None),
        or_(RoleAssignment.valid_from.is_(None), RoleAssignment.valid_from <= UTC_TODAY),
        or_(RoleAssignment.valid_until.is_(None), RoleAssignment.valid_until >= UTC_TODAY),
    )


def memberships() -> Select[Any, Any]:
    """`(user_id, organization_id)` of every live assignment (registered as a membership query)."""
    return select(
        RoleAssignment.user_id.label("user_id"),
        RoleAssignment.organization_id.label("organization_id"),
    ).where(active())


class AssignmentRepository:
    """The organization's assignments; `visible`, when given, keeps those of the accounts in a
    narrow reach."""

    def __init__(
        self, session: AsyncSession, scope: OrgScope, visible: ColumnElement[bool] | None = None
    ) -> None:
        self.session = session
        self.scope = scope
        self.visible = visible

    def scoped(self) -> Select[RoleAssignment]:
        statement = (
            select(RoleAssignment)
            .where(self.scope.where(RoleAssignment.organization_id))
            .options(selectinload(RoleAssignment.role))
        )
        return statement if self.visible is None else statement.where(self.visible)

    async def get(self, assignment_id: uuid.UUID) -> RoleAssignment | None:
        statement = (
            self.scoped()
            .where(RoleAssignment.id == assignment_id)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def page(self, query: ListQuery) -> Page[RoleAssignment]:
        return await paginate(self.session, self.scoped(), query)


async def holds_role(session: AsyncSession, user_id: uuid.UUID, role_id: uuid.UUID) -> bool:
    """Whether the user has a live assignment of the role, in any organization."""
    statement = select(
        select(RoleAssignment.id)
        .where(RoleAssignment.user_id == user_id, RoleAssignment.role_id == role_id, active())
        .exists()
    )
    return bool((await session.execute(statement)).scalar_one())


async def holds_system_role(session: AsyncSession, user_id: uuid.UUID) -> bool:
    statement = select(
        select(RoleAssignment.id)
        .join(Role, Role.id == RoleAssignment.role_id)
        .where(RoleAssignment.user_id == user_id, Role.is_system, active())
        .exists()
    )
    return bool((await session.execute(statement)).scalar_one())
