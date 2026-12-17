"""Where a signed-in user works, for the data scopes (ARCHITECTURE §6.3, PERMISSIONS §3).

`employees` registers the provider (`ModuleRegistry.placement_provider`). `access` asks it for the
caller's placement and team when it resolves a grant, and `users` asks it which accounts a narrow
reach covers. Without a provider, a narrow scope covers only the caller's own account.
"""

import uuid
from dataclasses import dataclass
from typing import Any, Protocol

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.scope import Reach


@dataclass(frozen=True)
class Placement:
    employee_id: uuid.UUID
    organization_id: uuid.UUID
    branch_id: uuid.UUID
    department_id: uuid.UUID
    # `/<root id>/…/<department id>/`: the department and its sub-departments share this prefix.
    department_path: str
    team_id: uuid.UUID | None
    job_position_id: uuid.UUID | None
    is_department_head: bool
    is_team_lead: bool


class PlacementProvider(Protocol):
    async def placement(
        self, session: AsyncSession, organization_id: uuid.UUID, user_id: uuid.UUID
    ) -> Placement | None:
        """The placement of the user's current employee record in the organization, if any."""
        ...

    async def team(self, session: AsyncSession, placement: Placement) -> frozenset[uuid.UUID]:
        """The `team` scope: the employee, everyone below them, and the team they lead."""
        ...

    def user_ids(self, organization_id: uuid.UUID, reach: Reach) -> Select[Any]:
        """The accounts of current employees in reach, for narrow scopes over user accounts."""
        ...


async def department_path_of(
    provider: PlacementProvider | None,
    session: AsyncSession,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
) -> str | None:
    """Where the user works, for what is meant for a department (`organizations.departments_over`).
    None for whoever isn't employed there."""
    if provider is None:
        return None
    placement = await provider.placement(session, organization_id, user_id)
    return None if placement is None else placement.department_path
