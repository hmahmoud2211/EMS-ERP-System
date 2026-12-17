"""Queries for leave requests and their days (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from datetime import date

from sqlalchemy import ColumnElement, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.interface import (
    OPEN_STATUSES,
    EmployeeRequestRepository,
    InstanceStatus,
)
from app.modules.employees.interface import of_employees_in
from app.modules.leave.models import HOLDING_STATUSES, LeaveDay, LeaveRequest
from app.shared.schemas.period import Period
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope


class LeaveRequestRepository(EmployeeRequestRepository[LeaveRequest]):
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        super().__init__(session, LeaveRequest, organization_id)

    async def away_in(
        self, scope: OrgScope, period: Period, query: ListQuery
    ) -> Page[LeaveRequest]:
        """Leave of the employees the scope reaches that is approved, or waits for it, on any day of
        the period."""
        statement = self.scoped(
            of_employees_in(scope, LeaveRequest.employee_id),
            LeaveRequest.status.in_((InstanceStatus.IN_REVIEW, InstanceStatus.APPROVED)),
            *_on(period),
        )
        return await paginate(self.session, statement, query)

    async def holding(self, employee_id: uuid.UUID, period: Period) -> Sequence[LeaveRequest]:
        """An employee's that keep any of those days from being asked for again."""
        return await self.all(
            LeaveRequest.employee_id == employee_id,
            LeaveRequest.status.in_(HOLDING_STATUSES),
            *_on(period),
        )

    async def undecided(
        self, employee_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, list[LeaveRequest]]:
        """By employee: what their balances still have to bear if it is approved."""
        by_employee: dict[uuid.UUID, list[LeaveRequest]] = defaultdict(list)
        if employee_ids:
            statement = self.scoped(
                LeaveRequest.employee_id.in_(employee_ids), LeaveRequest.status.in_(OPEN_STATUSES)
            )
            for each in (await self.session.execute(statement)).scalars():
                by_employee[each.employee_id].append(each)
        return by_employee

    async def approved_until(self, day: date) -> dict[uuid.UUID, list[uuid.UUID]]:
        """By employee: approved leave that lasts until that day or longer."""
        statement = (
            select(LeaveRequest.employee_id, LeaveRequest.id)
            .where(
                LeaveRequest.organization_id == self.organization_id,
                LeaveRequest.status == InstanceStatus.APPROVED,
                LeaveRequest.ends_on >= day,
            )
            .order_by(LeaveRequest.employee_id, LeaveRequest.starts_on)
        )
        by_employee: dict[uuid.UUID, list[uuid.UUID]] = defaultdict(list)
        for employee_id, request_id in await self.session.execute(statement):
            by_employee[employee_id].append(request_id)
        return by_employee

    async def days_of(self, request_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, list[LeaveDay]]:
        """By leave, in order."""
        by_request: dict[uuid.UUID, list[LeaveDay]] = defaultdict(list)
        if request_ids:
            statement = (
                select(LeaveDay)
                .where(
                    LeaveDay.organization_id == self.organization_id,
                    LeaveDay.leave_request_id.in_(request_ids),
                )
                .order_by(LeaveDay.leave_request_id, LeaveDay.leave_date)
                .execution_options(populate_existing=True)
            )
            for day in (await self.session.execute(statement)).scalars():
                by_request[day.leave_request_id].append(day)
        return by_request


def _on(period: Period) -> tuple[ColumnElement[bool], ...]:
    return (LeaveRequest.starts_on <= period.end, LeaveRequest.ends_on >= period.start)
