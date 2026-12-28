"""Usage checks that `projects` registers for the organization structure (ARCHITECTURE §6.3): a
branch, a department, or an organization stays active while a project of it isn't over."""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations.interface import usage
from app.modules.projects.enums import OVER
from app.modules.projects.models import Project
from app.shared.repositories.records import RecordRepository
from app.shared.services.usage import UsageCheck


def _projects_of(column: Any) -> UsageCheck:
    async def check(
        session: AsyncSession, organization_id: uuid.UUID, record_id: uuid.UUID
    ) -> bool:
        projects = RecordRepository(session, Project, organization_id)
        return await projects.any(column == record_id, Project.status.not_in(OVER))

    return check


USAGE_CHECKS: dict[str, UsageCheck] = {
    usage.ORGANIZATION: _projects_of(Project.organization_id),
    usage.BRANCH: _projects_of(Project.branch_id),
    usage.DEPARTMENT: _projects_of(Project.department_id),
}
