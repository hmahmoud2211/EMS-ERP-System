"""Public interface of `organizations`, the only part other modules may import (ARCHITECTURE §6.2).

- The structure models, for foreign keys and read-only summaries. Other modules never write them.
- Summary schemas, which other modules embed in their responses.
- `find`, which looks up a structure record within the caller's organization, and `find_all`, which
  looks up several of the organization's at once.
- `find_codes`: the ids of the organization's records that have these codes.
- `mapped_locations`: the active business locations with coordinates, to compare a position with.
- `departments_in`: a query condition, the departments a scope covers.
- `departments_over`: the same, the departments whose announcements, events, and request types
  somebody is meant to see.
- `active_organizations`: summaries of the active organizations, for the bootstrap.
- `letterhead`: the organization as its documents show who issues them (D-127).
- Usage-check targets, under which higher modules register checks (`app.shared.services.usage`).
"""

import uuid
from collections.abc import Collection, Sequence

from sqlalchemy import ColumnElement, false, literal, select, true
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.organizations import usage
from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.models import (
    Branch,
    BusinessLocation,
    CostCenter,
    Department,
    JobPosition,
    Organization,
    Team,
    TenantStructureRecord,
)
from app.modules.organizations.repositories.structure import StructureRepository, in_reach
from app.modules.organizations.schemas.common import (
    BranchSummary,
    BusinessLocationSummary,
    CostCenterSummary,
    DepartmentSummary,
    JobPositionSummary,
    OrganizationSummary,
    TeamSummary,
)
from app.modules.organizations.services.letterhead import Letterhead, letterhead
from app.shared.services.scope import OrgScope

__all__ = [
    "Branch",
    "BranchSummary",
    "BusinessLocation",
    "BusinessLocationSummary",
    "CostCenter",
    "CostCenterSummary",
    "Department",
    "DepartmentSummary",
    "JobPosition",
    "JobPositionSummary",
    "Letterhead",
    "Organization",
    "OrganizationSummary",
    "RecordStatus",
    "Team",
    "TeamSummary",
    "active_organizations",
    "departments_in",
    "departments_over",
    "find",
    "find_all",
    "find_codes",
    "letterhead",
    "mapped_locations",
    "usage",
]


async def find[ModelT: TenantStructureRecord](
    session: AsyncSession, scope: OrgScope, model: type[ModelT], record_id: uuid.UUID
) -> ModelT | None:
    """The scope's record of this type: a branch, department, cost center, or the like."""
    return await StructureRepository(session, model).get(scope, record_id)


async def find_all[ModelT: TenantStructureRecord](
    session: AsyncSession,
    organization_id: uuid.UUID,
    model: type[ModelT],
    ids: Collection[uuid.UUID],
) -> dict[uuid.UUID, ModelT]:
    """The organization's records of this type among `ids`, by id."""
    if not ids:
        return {}
    statement = select(model).where(model.organization_id == organization_id, model.id.in_(ids))
    return {record.id: record for record in (await session.execute(statement)).scalars()}


async def find_codes[ModelT: TenantStructureRecord](
    session: AsyncSession, organization_id: uuid.UUID, model: type[ModelT], codes: Collection[str]
) -> dict[str, uuid.UUID]:
    """The ids of the organization's records of this type, active or not, by code."""
    statement = select(model.code, model.id).where(
        model.organization_id == organization_id, model.code.in_(codes)
    )
    return dict((await session.execute(statement)).all())


async def mapped_locations(
    session: AsyncSession, organization_id: uuid.UUID
) -> Sequence[BusinessLocation]:
    """The active ones with coordinates, which come with a radius."""
    statement = select(BusinessLocation).where(
        BusinessLocation.organization_id == organization_id,
        BusinessLocation.status == RecordStatus.ACTIVE,
        BusinessLocation.latitude.is_not(None),
    )
    return (await session.execute(statement)).scalars().all()


def departments_in(scope: OrgScope) -> ColumnElement[bool]:
    """The departments a scope covers, for a query already filtered to its organization."""
    reach = scope.narrow_reach
    return true() if reach is None else in_reach(Department, reach)


def departments_over(path: str | None) -> ColumnElement[bool]:
    """The department with this path, and every one above it: what is for a department is for those
    under it too. None for somebody who works in no department."""
    if path is None:
        return false()
    # Paths hold only ids and slashes, so the LIKE prefix has no wildcard characters.
    return literal(path).startswith(Department.path)


async def active_organizations(
    session: AsyncSession, ids: Collection[uuid.UUID] | None
) -> list[OrganizationSummary]:
    """The active organizations among `ids`, or every active one for None, by code."""
    statement = select(Organization).where(Organization.status == RecordStatus.ACTIVE)
    if ids is not None:
        statement = statement.where(Organization.id.in_(ids))
    records = (await session.execute(statement.order_by(Organization.code))).scalars()
    return [OrganizationSummary.model_validate(record) for record in records]
