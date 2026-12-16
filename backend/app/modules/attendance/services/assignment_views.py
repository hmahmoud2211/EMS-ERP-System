"""Read models of what employees are given (D-103), with a fixed number of queries per page."""

import uuid
from collections.abc import Collection, Sequence
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.models import (
    AssignedDays,
    ScheduleAssignment,
    Shift,
    ShiftAssignment,
    WorkSchedule,
)
from app.modules.attendance.schemas.assignments import ScheduleAssignmentRead, ShiftAssignmentRead
from app.modules.employees.interface import employees_in
from app.modules.organizations.interface import (
    BusinessLocation,
    BusinessLocationSummary,
    find_all,
)
from app.shared.repositories.records import RecordRepository
from app.shared.services.scope import DataScope, OrgScope


class AssignmentViews:
    """Of records the caller may already see."""

    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def schedules(
        self, assignments: Sequence[ScheduleAssignment]
    ) -> list[ScheduleAssignmentRead]:
        ids = {each.work_schedule_id for each in assignments}
        schedules = await RecordRepository(self.session, WorkSchedule, self.organization_id).among(
            ids
        )
        return [
            ScheduleAssignmentRead.model_validate(
                {
                    **shared,
                    "work_schedule": schedules[each.work_schedule_id],
                    "cycle_offset": each.cycle_offset,
                }
            )
            for each, shared in zip(assignments, await self._shared(assignments), strict=True)
        ]

    async def shifts(self, assignments: Sequence[ShiftAssignment]) -> list[ShiftAssignmentRead]:
        ids = {each.shift_id for each in assignments if each.shift_id is not None}
        shifts = await RecordRepository(self.session, Shift, self.organization_id).among(ids)
        return [
            ShiftAssignmentRead.model_validate(
                {
                    **shared,
                    "shift": shifts[each.shift_id] if each.shift_id is not None else None,
                    "work_mode": each.work_mode,
                }
            )
            for each, shared in zip(assignments, await self._shared(assignments), strict=True)
        ]

    async def _shared(self, assignments: Sequence[AssignedDays]) -> list[dict[str, Any]]:
        scope = OrgScope(self.organization_id, DataScope.ORGANIZATION)
        employees = await employees_in(
            self.session, scope, {each.employee_id for each in assignments}
        )
        places = {each.business_location_id for each in assignments}
        locations = await locations_of(self.session, self.organization_id, places)
        return [
            {
                "id": each.id,
                "employee": employees[each.employee_id].summary,
                "starts_on": each.starts_on,
                "ends_on": each.ends_on,
                "business_location": locations.get(each.business_location_id),
                "version": each.version,
                "created_at": each.created_at,
                "updated_at": each.updated_at,
            }
            for each in assignments
        ]


async def locations_of(
    session: AsyncSession, organization_id: uuid.UUID, ids: Collection[uuid.UUID | None]
) -> dict[uuid.UUID | None, BusinessLocationSummary]:
    """By id. None has none."""
    named = [each for each in ids if each is not None]
    found = await find_all(session, organization_id, BusinessLocation, named)
    return {key: BusinessLocationSummary.model_validate(each) for key, each in found.items()}
