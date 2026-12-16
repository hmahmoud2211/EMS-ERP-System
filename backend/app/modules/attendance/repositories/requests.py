"""Queries for corrections and overtime requests (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection, Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import AttendanceRequest, CorrectionStay, Stay
from app.modules.attendance.models.requests import OPEN_STATUSES
from app.modules.employees.interface import of_employees_in
from app.shared.repositories.records import RecordRepository
from app.shared.services.query import ListQuery, Page, paginate
from app.shared.services.scope import OrgScope


class RequestRepository[ModelT: AttendanceRequest](RecordRepository[ModelT]):
    """Of one kind."""

    async def page_in(self, scope: OrgScope, query: ListQuery) -> Page[ModelT]:
        """Those of the employees the scope reaches."""
        statement = self.scoped(of_employees_in(scope, self.model.employee_id))
        return await paginate(self.session, statement, query)

    async def is_open(self, employee_id: uuid.UUID, on: date) -> bool:
        """Whether one for the day still waits to be decided."""
        return await self.any(
            self.model.employee_id == employee_id,
            self.model.work_date == on,
            self.model.status.in_(OPEN_STATUSES),
        )

    async def reached(self, scope: OrgScope, request_id: uuid.UUID) -> bool:
        return await self.any(
            self.model.id == request_id, of_employees_in(scope, self.model.employee_id)
        )


class CorrectionStays:
    """What corrections ask for, and what they replaced."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def of(
        self, correction_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, list[CorrectionStay]]:
        """By correction, in order of time."""
        by_correction: dict[uuid.UUID, list[CorrectionStay]] = defaultdict(list)
        if not correction_ids:
            return by_correction
        statement = (
            select(CorrectionStay)
            .where(
                CorrectionStay.organization_id == self.organization_id,
                CorrectionStay.correction_id.in_(correction_ids),
            )
            .order_by(CorrectionStay.correction_id, CorrectionStay.position)
            .execution_options(populate_existing=True)
        )
        for stay in (await self.session.execute(statement)).scalars():
            by_correction[stay.correction_id].append(stay)
        return by_correction

    async def replaced_by(self, correction_id: uuid.UUID) -> Sequence[Stay]:
        statement = (
            select(Stay)
            .where(
                Stay.organization_id == self.organization_id, Stay.replaced_by_id == correction_id
            )
            .order_by(Stay.check_in_at)
        )
        return (await self.session.execute(statement)).scalars().all()
