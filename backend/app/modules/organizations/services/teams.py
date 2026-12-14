"""Teams. Each team belongs to one department of the same organization."""

import uuid
from collections.abc import Mapping
from typing import ClassVar

from app.core.exceptions import AppError
from app.modules.organizations import usage
from app.modules.organizations.models import Department, Team
from app.modules.organizations.schemas.teams import TeamCreate, TeamUpdate
from app.modules.organizations.services.structure import StructureService
from app.shared.services.versioning import ensure_version


class TeamService(StructureService[Team]):
    model = Team
    usage_target = usage.TEAM
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_teams_organization_id_code": "code",
        "fk_teams_organization_id_department_id_departments": "department_id",
    }

    async def create(self, payload: TeamCreate) -> Team:
        values = payload.model_dump()
        await self._require_active("department_id", Department, values["department_id"])
        return await self._insert(values)

    async def update(self, team_id: uuid.UUID, payload: TeamUpdate) -> Team:
        team = await self.get(team_id)
        ensure_version(team.version, payload.version)
        changes = payload.changes()
        if changes.get("department_id", team.department_id) != team.department_id:
            await self._require_active("department_id", Department, changes["department_id"])
        return await self._update(team, payload.version, changes)

    async def activation_blocker(self, record: Team) -> AppError | None:
        return self._parent_blocker(record.department)
