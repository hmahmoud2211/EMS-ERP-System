"""How a workflow step finds the manager of a project (D-089, D-137): `projects.project_manager`.

It knows the projects of this module's records. Records of other modules that are for a project,
such as purchase requests (P6-15) and timesheets (P5-06), are added with them; until then the step
finds nobody for theirs, and the engine leaves it to an administrator."""

import uuid
from collections.abc import Sequence
from typing import Final

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import PROJECT_BUDGET, Project, ProjectBudget
from app.shared.services.approvers import ApproverResolver, ResolutionContext


class NoConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")


async def _project_manager(
    session: AsyncSession, context: ResolutionContext, _: NoConfig
) -> Sequence[uuid.UUID]:
    if context.entity_type != PROJECT_BUDGET:
        return []
    statement = (
        select(Project.manager_user_id)
        .join(ProjectBudget, ProjectBudget.project_id == Project.id)
        .where(
            Project.organization_id == context.organization_id,
            ProjectBudget.id == context.entity_id,
        )
    )
    return list((await session.execute(statement)).scalars())


PROJECT_MANAGER: Final = ApproverResolver("projects.project_manager", NoConfig, _project_manager)
