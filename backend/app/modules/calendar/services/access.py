"""Who sees an event, and who may change it (D-093, PERMISSIONS §3).

With `calendar.view` a person sees an event when:

- they organize it, or are invited to it;
- it is the whole organization's; or
- it is a department's, and they work in that department or one under it, or their
  `calendar.events.manage` covers the department.

The organizer changes their own events, while they still hold `calendar.events.create`. Anyone
else needs `calendar.events.manage` over the event's audience. A meeting only its invitees see is
its organizer's alone: a manager neither sees nor changes it.
"""

import uuid

from sqlalchemy import ColumnElement, and_, false, literal, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext, Grant
from app.modules.calendar import permissions
from app.modules.calendar.enums import EventVisibility
from app.modules.calendar.models import CalendarEvent, EventAttendee
from app.modules.organizations.interface import Department, departments_in, find
from app.shared.registries import ModuleRegistry
from app.shared.services.scope import OrgScope


class EventAccess:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, caller: AccessContext
    ) -> None:
        self.session = session
        self.placements = registry.placement_provider
        self.caller = caller
        self.organization_id = caller.organization_id
        self.user_id = caller.principal.user_id

    def _scope(self, grant: Grant) -> OrgScope:
        return OrgScope(self.organization_id, grant.scope, grant.reach)

    async def visible(self) -> ColumnElement[bool]:
        invited = (
            select(EventAttendee.user_id)
            .where(
                EventAttendee.calendar_event_id == CalendarEvent.id,
                EventAttendee.user_id == self.user_id,
            )
            .exists()
        )
        departments = select(Department.id).where(
            Department.organization_id == self.organization_id,
            or_(await self._works_under(), await self._manages_departments()),
        )
        return or_(
            CalendarEvent.organizer_user_id == self.user_id,
            invited,
            CalendarEvent.visibility == EventVisibility.ORGANIZATION,
            and_(
                CalendarEvent.visibility == EventVisibility.DEPARTMENT,
                CalendarEvent.department_id.in_(departments),
            ),
        )

    async def _works_under(self) -> ColumnElement[bool]:
        """The caller's department and every one above it."""
        if self.placements is None:
            return false()
        placement = await self.placements.placement(
            self.session, self.organization_id, self.user_id
        )
        if placement is None:
            return false()
        # Paths hold only ids and slashes, so the LIKE prefix has no wildcard characters.
        return literal(placement.department_path).startswith(Department.path)

    async def _manages_departments(self) -> ColumnElement[bool]:
        grant = await self.caller.grant_for(permissions.EVENTS_MANAGE)
        return false() if grant is None else departments_in(self._scope(grant))

    async def covers(
        self, grant: Grant, visibility: EventVisibility, department_id: uuid.UUID | None
    ) -> bool:
        """Whether the grant's scope reaches everyone the event is for."""
        if visibility is EventVisibility.INVITEES:
            return True
        scope = self._scope(grant)
        if visibility is EventVisibility.ORGANIZATION or department_id is None:
            return scope.is_organization_wide
        return await find(self.session, scope, Department, department_id) is not None

    async def authority(self, event: CalendarEvent) -> Grant | None:
        """The grant that lets the caller change the event, if any."""
        if event.organizer_user_id == self.user_id:
            return await self.caller.grant_for(permissions.EVENTS_CREATE)
        visibility = EventVisibility(event.visibility)
        grant = await self.caller.grant_for(permissions.EVENTS_MANAGE)
        if grant is None or visibility is EventVisibility.INVITEES:
            return None
        covered = await self.covers(grant, visibility, event.department_id)
        return grant if covered else None
