"""Who reads an announcement, and who writes it (D-111, PERMISSIONS §3).

With `communication.announcements.view` a person reads what is published, until the last day it is
shown, for the whole organization or for a department they work in or under. Whoever holds
`communication.announcements.publish` over its audience also reads its draft, and it once it is
over, and changes it.
"""

import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import ColumnElement, and_, false, or_, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller, Grant
from app.modules.communication import permissions
from app.modules.communication.enums import AnnouncementStatus
from app.modules.communication.models import Announcement
from app.modules.organizations.interface import (
    Department,
    Organization,
    departments_in,
    departments_over,
    find,
)
from app.shared.registries import ModuleRegistry
from app.shared.services.placement import department_path_of
from app.shared.services.scope import OrgScope


class AnnouncementAccess:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, caller: Caller, now: datetime
    ) -> None:
        self.session = session
        self.placements = registry.placement_provider
        self.caller = caller
        self.organization_id = caller.organization_id
        self.now = now

    async def readable(self) -> ColumnElement[bool]:
        """What the caller is told now."""
        if await self.caller.grant_for(permissions.VIEW) is None:
            return false()
        organization = await self.session.get_one(Organization, self.organization_id)
        today = self.now.astimezone(ZoneInfo(organization.timezone)).date()
        path = await department_path_of(
            self.placements, self.session, self.organization_id, self.caller.principal.user_id
        )
        return and_(
            Announcement.status == AnnouncementStatus.PUBLISHED,
            or_(Announcement.expires_on.is_(None), Announcement.expires_on >= today),
            or_(Announcement.department_id.is_(None), self._of(departments_over(path))),
        )

    async def managed(self) -> ColumnElement[bool]:
        """What the caller may write, whatever its status."""
        grant = await self.caller.grant_for(permissions.PUBLISH)
        if grant is None:
            return false()
        scope = self._scope(grant)
        return true() if scope.is_organization_wide else self._of(departments_in(scope))

    async def visible(self) -> ColumnElement[bool]:
        return or_(await self.readable(), await self.managed())

    async def covers(self, department_id: uuid.UUID | None) -> bool:
        """Whether the caller may publish to everyone it is for."""
        grant = await self.caller.grant_for(permissions.PUBLISH)
        if grant is None:
            return False
        scope = self._scope(grant)
        if department_id is None:
            return scope.is_organization_wide
        return await find(self.session, scope, Department, department_id) is not None

    def _of(self, departments: ColumnElement[bool]) -> ColumnElement[bool]:
        among = select(Department.id).where(
            Department.organization_id == self.organization_id, departments
        )
        return Announcement.department_id.in_(among)

    def _scope(self, grant: Grant) -> OrgScope:
        return OrgScope(self.organization_id, grant.scope, grant.reach)
