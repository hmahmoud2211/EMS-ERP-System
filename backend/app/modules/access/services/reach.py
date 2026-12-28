"""How far a set of grants reaches (PERMISSIONS §1, §3; D-072).

Each grant is a role's data scope under one assignment:

- An assignment to a branch, a department, or a project caps the scope there: `department_manager`
  assigned to the Automation department sees that department's subtree, even with a wider role
  scope. One over a project reaches that project, and not the others the user works on (D-139).
- Below the cap, or without one, a narrow scope is anchored to the user's own placement: their
  branch, their department's subtree, their team (themselves, their reports, the team they lead),
  or their own records.
- The widest scope wins. Narrow grants add their anchors together, so the reach is their union.
- `project` reaches the user's own records and the projects they work on, which the projects module
  tells (D-135).
- A grant that has nothing to anchor to, such as `department` for someone with no employee record,
  or `project` without the projects module, reaches nothing.
"""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Grant
from app.modules.access.enums import AssignmentScope
from app.modules.access.repositories.grants import department_path
from app.shared.services.placement import Placement, PlacementProvider
from app.shared.services.project_reach import ProjectReach
from app.shared.services.scope import SCOPE_ORDER, DataScope, Reach, widest

_CAPS: Final = {
    AssignmentScope.BRANCH: DataScope.BRANCH,
    AssignmentScope.DEPARTMENT: DataScope.DEPARTMENT,
    AssignmentScope.PROJECT: DataScope.PROJECT,
}
_ORGANIZATION_WIDE: Final = frozenset({DataScope.ORGANIZATION, DataScope.ALL})


class Anchors:
    """The lookups a reach is built from, each made once: several permissions can share them."""

    def __init__(
        self,
        session: AsyncSession,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        placement: Placement | None,
        placements: PlacementProvider | None,
        *,
        project_reach: ProjectReach | None = None,
    ) -> None:
        self.session = session
        self.organization_id = organization_id
        self.user_id = user_id
        self.placement = placement
        self.placements = placements
        self.project_reach = project_reach
        self._projects: Reach | None = None
        self._paths: dict[uuid.UUID, str | None] = {}
        self._team: frozenset[uuid.UUID] | None = None

    async def department_path(self, department_id: uuid.UUID) -> str | None:
        if department_id not in self._paths:
            path = await department_path(self.session, self.organization_id, department_id)
            self._paths[department_id] = path
        return self._paths[department_id]

    async def team(self, placement: Placement, placements: PlacementProvider) -> Reach:
        if self._team is None:
            self._team = await placements.team(self.session, placement)
        return Reach(employee_ids=self._team)

    async def projects(self) -> Reach | None:
        """None without the projects module."""
        if self._projects is None and self.project_reach is not None:
            ids = await self.project_reach(self.session, self.organization_id, self.user_id)
            self._projects = Reach(project_ids=ids)
        return self._projects


class GrantBuilder:
    def __init__(self, anchors: Anchors) -> None:
        self.anchors = anchors
        self.user_id = anchors.user_id
        self.placement = anchors.placement
        self.placements = anchors.placements
        self.scopes: list[DataScope] = []
        self.reach = Reach()

    async def add(
        self, granted: DataScope, scope_type: AssignmentScope, scope_id: uuid.UUID | None
    ) -> None:
        cap = _CAPS.get(scope_type)
        if cap is not None and SCOPE_ORDER.index(granted) >= SCOPE_ORDER.index(cap):
            scope, reach = cap, await self._assigned(cap, scope_id)
        else:
            scope, reach = granted, await self._own(granted)
        if reach is not None:
            self.scopes.append(scope)
            self.reach |= reach

    def grant(self, permission: str) -> Grant | None:
        if not self.scopes:
            return None
        scope = widest(self.scopes)
        return Grant(permission, scope, None if scope in _ORGANIZATION_WIDE else self.reach)

    async def _assigned(self, cap: DataScope, scope_id: uuid.UUID | None) -> Reach | None:
        """The place an assignment is limited to."""
        if scope_id is None:
            return None
        if cap is DataScope.BRANCH:
            return Reach(branch_ids=frozenset({scope_id}))
        if cap is DataScope.DEPARTMENT:
            path = await self.anchors.department_path(scope_id)
            return Reach(department_paths=frozenset({path})) if path is not None else None
        if self.anchors.project_reach is None:
            return None  # Without the projects module.
        return Reach(project_ids=frozenset({scope_id}))

    async def _own(self, scope: DataScope) -> Reach | None:
        """The user's own anchor for a scope, from their placement."""
        if scope in _ORGANIZATION_WIDE:
            return Reach()
        mine = Reach(user_ids=frozenset({self.user_id}))
        if scope is DataScope.PROJECT:
            projects = await self.anchors.projects()
            return None if projects is None else mine | projects
        placement = self.placement
        if placement is None:
            return mine if scope is DataScope.OWN else None
        anchors = {
            DataScope.OWN: Reach(employee_ids=frozenset({placement.employee_id})),
            DataScope.DEPARTMENT: Reach(department_paths=frozenset({placement.department_path})),
            DataScope.BRANCH: Reach(branch_ids=frozenset({placement.branch_id})),
        }
        if scope is DataScope.TEAM and self.placements is not None:
            return mine | await self.anchors.team(placement, self.placements)
        anchor = anchors.get(scope)
        if anchor is None:
            return None
        return mine | anchor if scope is DataScope.OWN else anchor
