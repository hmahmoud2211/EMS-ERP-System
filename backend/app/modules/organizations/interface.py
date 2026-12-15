"""Public interface of `organizations`, the only part other modules may import (ARCHITECTURE §6.2).

- The structure models, for foreign keys and read-only summaries. Other modules never write them.
- Summary schemas, which other modules embed in their responses.
- `find`, which looks up a structure record within the caller's organization.
- `active_organizations`: summaries of the active organizations, for the bootstrap.
- Usage-check targets, under which higher modules register checks (`app.shared.services.usage`).
"""

import uuid
from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations import usage
from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.models import (
    Branch,
    Department,
    JobPosition,
    Organization,
    Team,
    TenantStructureRecord,
)
from app.modules.organizations.repositories.structure import StructureRepository
from app.modules.organizations.schemas.common import (
    BranchSummary,
    DepartmentSummary,
    JobPositionSummary,
    OrganizationSummary,
    TeamSummary,
)
from app.shared.services.scope import OrgScope

__all__ = [
    "Branch",
    "BranchSummary",
    "Department",
    "DepartmentSummary",
    "JobPosition",
    "JobPositionSummary",
    "Organization",
    "OrganizationSummary",
    "RecordStatus",
    "Team",
    "TeamSummary",
    "active_organizations",
    "find",
    "usage",
]


async def find[ModelT: TenantStructureRecord](
    session: AsyncSession, scope: OrgScope, model: type[ModelT], record_id: uuid.UUID
) -> ModelT | None:
    """The branch, department, team, or position of the scope's organization, or None."""
    return await StructureRepository(session, model).get(scope, record_id)


async def active_organizations(
    session: AsyncSession, ids: Collection[uuid.UUID] | None
) -> list[OrganizationSummary]:
    """The active organizations among `ids`, or every active one for None, by code."""
    statement = select(Organization).where(Organization.status == RecordStatus.ACTIVE)
    if ids is not None:
        statement = statement.where(Organization.id.in_(ids))
    records = (await session.execute(statement.order_by(Organization.code))).scalars()
    return [OrganizationSummary.model_validate(record) for record in records]
