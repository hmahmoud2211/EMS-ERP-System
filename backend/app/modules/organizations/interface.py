"""Public interface of `organizations`, the only part other modules may import (ARCHITECTURE §6.2).

- The structure models, for foreign keys and read-only summaries. Other modules never write them.
- Summary schemas, which other modules embed in their responses.
- `find`, which looks up a structure record within the caller's organization.
- Usage-check targets, under which higher modules register checks (`app.shared.services.usage`).
"""

import uuid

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
    "RecordStatus",
    "Team",
    "TeamSummary",
    "find",
    "usage",
]


async def find[ModelT: TenantStructureRecord](
    session: AsyncSession, scope: OrgScope, model: type[ModelT], record_id: uuid.UUID
) -> ModelT | None:
    """The branch, department, team, or position of the scope's organization, or None."""
    return await StructureRepository(session, model).get(scope, record_id)
