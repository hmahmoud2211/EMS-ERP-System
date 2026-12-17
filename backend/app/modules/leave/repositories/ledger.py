"""Queries for the leave ledger (Rule §11: never commits)."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import of_employees_in
from app.modules.leave.enums import LeaveEntryKind
from app.modules.leave.models import LeaveLedgerEntry
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope

# An employee, and a type of leave.
type Holding = tuple[uuid.UUID, uuid.UUID]


@dataclass(frozen=True, slots=True)
class Movement:
    """What one kind of entry comes to on a day."""

    holding: Holding
    kind: LeaveEntryKind
    on: date
    days: Decimal


class LedgerRepository(RecordRepository[LeaveLedgerEntry]):
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        super().__init__(session, LeaveLedgerEntry, organization_id)

    async def page_in(self, scope: OrgScope, query: ListQuery) -> Page[LeaveLedgerEntry]:
        """Of the employees the scope reaches."""
        statement = self.scoped(of_employees_in(scope, LeaveLedgerEntry.employee_id))
        return await paginate(self.session, statement, query)

    async def before(
        self, employee_ids: Collection[uuid.UUID], day: date
    ) -> dict[Holding, Decimal]:
        """What everything before the day comes to."""
        entry = LeaveLedgerEntry
        statement = (
            select(entry.employee_id, entry.leave_type_id, func.sum(entry.days))
            .where(*self._of(employee_ids), entry.effective_on < day)
            .group_by(entry.employee_id, entry.leave_type_id)
        )
        rows = await self.session.execute(statement)
        return {(employee_id, type_id): days for employee_id, type_id, days in rows}

    async def since(self, employee_ids: Collection[uuid.UUID], day: date) -> list[Movement]:
        """What happened on each day from then on, without what cancels itself out."""
        entry = LeaveLedgerEntry
        days = func.sum(entry.days)
        key = (entry.employee_id, entry.leave_type_id, entry.kind, entry.effective_on)
        statement = (
            select(*key, days)
            .where(*self._of(employee_ids), entry.effective_on >= day)
            .group_by(*key)
            .having(days != 0)
            .order_by(*key)
        )
        return [
            Movement((employee_id, type_id), LeaveEntryKind(kind), on, total)
            for employee_id, type_id, kind, on, total in await self.session.execute(statement)
        ]

    async def taken_by(self, request_id: uuid.UUID) -> dict[tuple[uuid.UUID, date], Decimal]:
        """What a leave took, by type and day."""
        entry = LeaveLedgerEntry
        statement = (
            select(entry.leave_type_id, entry.effective_on, func.sum(entry.days))
            .where(
                entry.organization_id == self.organization_id,
                entry.leave_request_id == request_id,
            )
            .group_by(entry.leave_type_id, entry.effective_on)
        )
        rows = await self.session.execute(statement)
        return {(type_id, on): days for type_id, on, days in rows}

    def _of(self, employee_ids: Collection[uuid.UUID]) -> tuple[ColumnElement[bool], ...]:
        entry = LeaveLedgerEntry
        return (
            entry.organization_id == self.organization_id,
            entry.employee_id.in_(employee_ids),
        )
