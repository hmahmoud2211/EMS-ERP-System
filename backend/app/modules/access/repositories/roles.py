"""Queries for roles. Repositories never commit (Rule §11).

The roles visible in an organization are the group-wide ones (templates and the system role) and
the organization's own; another organization's roles are never found.
"""

import uuid

from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.access.enums import SUPER_ADMIN
from app.modules.access.models import Role, RolePermission
from app.shared.services.query import ListQuery, Page, paginate

_WITH_PERMISSIONS = selectinload(Role.permissions).selectinload(RolePermission.permission)


class RoleRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    def visible(self) -> Select[Role]:
        return select(Role).where(
            or_(Role.organization_id.is_(None), Role.organization_id == self.organization_id)
        )

    async def get(self, role_id: uuid.UUID) -> Role | None:
        """The role with its permissions and fresh column values, or None if not visible."""
        statement = (
            self.visible()
            .where(Role.id == role_id)
            .options(_WITH_PERMISSIONS)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def page(self, query: ListQuery) -> Page[Role]:
        return await paginate(self.session, self.visible(), query)

    async def system_role(self) -> Role | None:
        statement = select(Role).where(
            Role.organization_id.is_(None), Role.code == SUPER_ADMIN, Role.is_system
        )
        return (await self.session.execute(statement)).scalar_one_or_none()
