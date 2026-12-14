"""Queries for branches, departments, teams, and positions. Repositories never commit (Rule §11).

Every query starts from `scoped()`, which applies the organization filter from the caller's
OrgScope, so a record of another organization is never found.
"""

import uuid
from typing import Any

from sqlalchemy import Select, exists, func, select, update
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
from app.shared.services.scope import OrgScope

# The summaries each record's Read schema embeds, loaded with the record (no N+1).
_SUMMARIES: dict[type[TenantStructureRecord], tuple[ExecutableOption, ...]] = {
    Branch: (),
    Department: (selectinload(Department.branch), selectinload(Department.parent)),
    Team: (selectinload(Team.department),),
    JobPosition: (selectinload(JobPosition.department),),
}


class StructureRepository[ModelT: TenantStructureRecord]:
    def __init__(self, session: AsyncSession, model: type[ModelT]) -> None:
        self.session = session
        self.model = model

    def scoped(self, scope: OrgScope) -> Select[ModelT]:
        return (
            select(self.model)
            .where(scope.where(self.model.organization_id))
            .options(*_SUMMARIES[self.model])
        )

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
