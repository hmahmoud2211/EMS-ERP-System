"""Queries for employee records and reporting lines. Repositories never commit (Rule §11).

Every query applies the organization filter from the caller's OrgScope, and record lookups also
apply a narrow grant's reach. Reporting lines are walked with recursive queries, one round trip
each, and a depth limit that stops a corrupted chain.
"""

import uuid
from collections.abc import Sequence
from typing import Any

from sqlalchemy import Select, exists, literal, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.modules.employees.enums import CURRENT_STATUSES, EmployeeStatus
from app.modules.employees.models import Employee
from app.modules.employees.repositories.reach import in_reach
from app.shared.services.locks import lock_for_transaction
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope

# Far deeper than any real organization chart.
MAX_CHAIN_DEPTH = 50
REPORTING_LINES_LOCK = "employees.reporting_lines"

RECORD_SUMMARIES = (
    selectinload(Employee.branch),
    selectinload(Employee.department),
    selectinload(Employee.team),
    selectinload(Employee.job_position),
    selectinload(Employee.manager),
)
DIRECTORY_SUMMARIES = (selectinload(Employee.department), selectinload(Employee.job_position))


class EmployeeRepository:
    def __init__(self, session: AsyncSession, scope: OrgScope) -> None:
        self.session = session
        self.scope = scope

    def scoped(self) -> Select[Employee]:
        """The organization's records, narrowed to the reach of a narrow grant (D-072)."""
        statement = select(Employee).where(self.scope.where(Employee.organization_id))
        reach = self.scope.narrow_reach
        return statement if reach is None else statement.where(in_reach(reach))

    def directory(self) -> Select[Employee]:
        """Active employees only, with the summaries a directory entry shows."""
        return (
            self.scoped()
            .where(Employee.status == EmployeeStatus.ACTIVE)
            .options(*DIRECTORY_SUMMARIES)
        )

    async def get(self, employee_id: uuid.UUID) -> Employee | None:
        """The record with fresh column values and every summary, or None if outside the scope."""
        statement = (
            self.scoped()
            .where(Employee.id == employee_id)
            .options(*RECORD_SUMMARIES)
            .execution_options(populate_existing=True)
        )
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def reaches(self, employee_id: uuid.UUID, *conditions: Any) -> bool:
        """Whether the employee is within the scope, and meets the conditions."""
        statement = self.scoped().where(Employee.id == employee_id, *conditions)
        found = await self.session.execute(statement.with_only_columns(Employee.id))
        return found.scalar_one_or_none() is not None

    async def lock(self, employee_id: uuid.UUID) -> Employee | None:
        """The record without its summaries, which nobody else changes until the transaction ends.
        Changes to what belongs to one employee wait for each other here."""
        statement = self.scoped().where(Employee.id == employee_id).with_for_update()
        statement = statement.execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def page(self, query: ListQuery) -> Page[Employee]:
        statement = self.scoped().options(*RECORD_SUMMARIES)
        return await paginate(self.session, statement, query)

    async def find_active(self, employee_ids: Sequence[uuid.UUID]) -> dict[uuid.UUID, Employee]:
        statement = self.directory().where(Employee.id.in_(employee_ids))
        return {e.id: e for e in (await self.session.execute(statement)).scalars()}

    async def direct_reports(self, employee_id: uuid.UUID) -> list[Employee]:
        """Active direct reports, by name."""
        statement = (
            self.directory()
            .where(Employee.manager_employee_id == employee_id)
            .order_by(Employee.full_name_en, Employee.full_name_ar, Employee.id)
        )
        return list((await self.session.execute(statement)).scalars())

    async def has_current_reports(self, employee_id: uuid.UUID) -> bool:
        """Whether anyone still employed (active or suspended) reports to the employee."""
        condition = exists().where(
            self.scope.where(Employee.organization_id),
            Employee.manager_employee_id == employee_id,
            Employee.status.in_(CURRENT_STATUSES),
        )
        return bool((await self.session.execute(select(condition))).scalar_one())

    async def manager_chain(self, employee_id: uuid.UUID) -> list[uuid.UUID]:
        """The employee's managers, nearest first: manager, manager's manager, and so on."""
        start = select(Employee.manager_employee_id.label("id"), literal(1).label("depth")).where(
            self.scope.where(Employee.organization_id),
            Employee.id == employee_id,
            Employee.manager_employee_id.is_not(None),
        )
        chain = start.cte("manager_chain", recursive=True)
        step = (
            select(Employee.manager_employee_id, chain.c.depth + 1)
            .join(chain, Employee.id == chain.c.id)
            .where(Employee.manager_employee_id.is_not(None), chain.c.depth < MAX_CHAIN_DEPTH)
        )
        chain = chain.union_all(step)
        rows = await self.session.execute(select(chain.c.id).order_by(chain.c.depth))
        return list(rows.scalars())

    async def report_ids(self, employee_id: uuid.UUID) -> list[uuid.UUID]:
        """Everyone below the employee in the reporting line, direct reports first."""
        start = select(Employee.id.label("id"), literal(1).label("depth")).where(
            self.scope.where(Employee.organization_id),
            Employee.manager_employee_id == employee_id,
        )
        tree = start.cte("reports", recursive=True)
        step = (
            select(Employee.id, tree.c.depth + 1)
            .join(tree, Employee.manager_employee_id == tree.c.id)
            .where(tree.c.depth < MAX_CHAIN_DEPTH)
        )
        tree = tree.union_all(step)
        rows = await self.session.execute(select(tree.c.id).order_by(tree.c.depth, tree.c.id))
        return list(rows.scalars())

    async def lock_reporting_lines(self) -> None:
        """Serializes reporting-line changes in the organization until the transaction ends.

        Two concurrent changes could otherwise each pass their check and together break a rule: form
        a loop, or leave someone reporting to a manager who has just left.
        """
        await lock_for_transaction(self.session, REPORTING_LINES_LOCK, self.scope.organization_id)
