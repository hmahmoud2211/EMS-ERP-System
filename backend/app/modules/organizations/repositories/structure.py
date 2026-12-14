"""Queries for branches, departments, teams, and positions. Repositories never commit (Rule §11).

Every query starts from `scoped()`, which applies the organization filter from the caller's
OrgScope, so a record of another organization is never found, and a narrow grant's reach.
"""

import uuid
from typing import Any

from sqlalchemy import ColumnElement, Select, exists, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.base import ExecutableOption

from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.models import (
    Branch,
    Department,
    JobPosition,
    Team,
    TenantStructureRecord,
)
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope, Reach

# The summaries each record's Read schema embeds, loaded with the record (no N+1).
_SUMMARIES: dict[type[TenantStructureRecord], tuple[ExecutableOption, ...]] = {
    Branch: (),
    Department: (selectinload(Department.branch), selectinload(Department.parent)),
    Team: (selectinload(Team.department),),
    JobPosition: (selectinload(JobPosition.department),),
}


def in_reach(model: type[TenantStructureRecord], reach: Reach) -> ColumnElement[bool]:
    """What a narrow grant shows of the structure (D-052, D-072): the branches it reaches, the
    departments in those branches or under its departments, their teams and positions, and the
    positions that belong to no department."""
    departments = or_(
        reach.in_branches(Department.branch_id), reach.in_departments(Department.path)
    )
    if model is Branch:
        return reach.in_branches(Branch.id)
    if model is Department:
        return departments
    department_ids = select(Department.id).where(departments)
    if model is Team:
        return Team.department_id.in_(department_ids)
    return or_(JobPosition.department_id.is_(None), JobPosition.department_id.in_(department_ids))


class StructureRepository[ModelT: TenantStructureRecord]:
    def __init__(self, session: AsyncSession, model: type[ModelT]) -> None:
        self.session = session
        self.model = model

    def scoped(self, scope: OrgScope) -> Select[ModelT]:
        statement = (
            select(self.model)
            .where(scope.where(self.model.organization_id))
            .options(*_SUMMARIES[self.model])
        )
        reach = scope.narrow_reach
        return statement if reach is None else statement.where(in_reach(self.model, reach))

    async def get(self, scope: OrgScope, record_id: uuid.UUID) -> ModelT | None:
        """The record with fresh column values and summaries, or None if outside the scope."""
        statement = (
            self.scoped(scope)
            .where(self.model.id == record_id)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def page(self, scope: OrgScope, query: ListQuery) -> Page[ModelT]:
        return await paginate(self.session, self.scoped(scope), query)


async def any_active(session: AsyncSession, scope: OrgScope, model: Any, *conditions: Any) -> bool:
    """Whether an active record of `model` in the scope matches every condition."""
    statement = select(
        exists().where(
            scope.where(model.organization_id), model.status == RecordStatus.ACTIVE, *conditions
        )
    )
    return bool((await session.execute(statement)).scalar_one())


async def department_has_active_dependents(
    session: AsyncSession, scope: OrgScope, department_id: uuid.UUID
) -> bool:
    """Active sub-departments, teams, or positions keep a department from being deactivated."""
    return (
        await any_active(session, scope, Department, Department.parent_id == department_id)
        or await any_active(session, scope, Team, Team.department_id == department_id)
        or await any_active(session, scope, JobPosition, JobPosition.department_id == department_id)
    )


async def department_has_child_outside_branch(
    session: AsyncSession, scope: OrgScope, department_id: uuid.UUID, branch_id: uuid.UUID
) -> bool:
    statement = select(
        exists().where(
            scope.where(Department.organization_id),
            Department.parent_id == department_id,
            Department.branch_id.is_distinct_from(branch_id),
        )
    )
    return bool((await session.execute(statement)).scalar_one())


async def move_department_subtree(
    session: AsyncSession, scope: OrgScope, old_prefix: str, new_prefix: str
) -> None:
    """Rewrites the materialized path of every descendant after its ancestor moved.

    Paths contain only UUIDs and slashes, so the LIKE prefix has no wildcard characters.
    """
    statement = (
        update(Department)
        .where(
            scope.where(Department.organization_id),
            Department.path.like(f"{old_prefix}%"),
            Department.path != old_prefix,
        )
        .values(path=new_prefix + func.substr(Department.path, len(old_prefix) + 1))
        .execution_options(synchronize_session=False)
    )
    await session.execute(statement)
