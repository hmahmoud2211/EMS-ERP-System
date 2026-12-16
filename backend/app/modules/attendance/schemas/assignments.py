"""Schemas for what employees are given: a schedule, or another shift for some days (D-103)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar, Final

from pydantic import Field

from app.modules.attendance.enums import WorkMode
from app.modules.attendance.models.assignments import SHIFT_MAX_DAYS
from app.modules.attendance.models.schedules import CYCLE_DAYS_RANGE
from app.modules.attendance.schemas.shifts import ShiftSummary
from app.modules.attendance.schemas.work_schedules import WorkScheduleSummary
from app.modules.employees.interface import EmployeeSummary
from app.modules.organizations.interface import BusinessLocationSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day

MAX_EMPLOYEES: Final = 200

type EmployeeIds = Annotated[list[uuid.UUID], Field(min_length=1, max_length=MAX_EMPLOYEES)]
CycleOffset = Annotated[
    int,
    Field(
        ge=0,
        lt=CYCLE_DAYS_RANGE[1],
        description="How many days ahead of the schedule's own cycle they are, such as another crew"
        " of the same rota. Less than the cycle, and 0 for a weekly schedule",
    ),
]
_LOCATION = "Where they work when they are neither remote nor at their branch"


class ScheduleAssignmentCreate(RequestSchema):
    """All of them are given it, or none is.

    On its days it replaces the schedule each of them had, which ends the day before and goes on
    after `ends_on` where it was to last longer. Without `ends_on` it is for good, and then
    somebody with another one planned for later is in the way.
    """

    employee_ids: EmployeeIds
    work_schedule_id: uuid.UUID
    starts_on: Day
    ends_on: Day | None = Field(default=None, description="The last day. Null: for good")
    cycle_offset: CycleOffset = 0
    business_location_id: uuid.UUID | None = Field(default=None, description=_LOCATION)


class ScheduleAssignmentUpdate(UpdateSchema):
    """Another schedule is another assignment."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"starts_on", "cycle_offset"})

    starts_on: Day | None = None
    ends_on: Day | None = Field(default=None, description="The last day. Null: for good")
    cycle_offset: CycleOffset | None = None
    business_location_id: uuid.UUID | None = Field(default=None, description=_LOCATION)


class ShiftAssignmentCreate(RequestSchema):
    """All of them are given it, or none is. It replaces what they were given before for those
    days, and comes before their schedule and the holidays."""

    employee_ids: EmployeeIds
    shift_id: uuid.UUID | None = Field(description="Null: those days are off")
    starts_on: Day
    ends_on: Day = Field(description=f"The last day, at most {SHIFT_MAX_DAYS} in all")
    work_mode: WorkMode | None = Field(
        default=None, description="`office` when left out. Only with a shift"
    )
    business_location_id: uuid.UUID | None = Field(
        default=None, description="Null: where their schedule says. Only with a shift worked there"
    )


class AssignmentRead(ResponseSchema):
    id: uuid.UUID
    employee: EmployeeSummary
    starts_on: date
    ends_on: date | None
    business_location: BusinessLocationSummary | None
    version: int
    created_at: datetime
    updated_at: datetime


class ScheduleAssignmentRead(AssignmentRead):
    work_schedule: WorkScheduleSummary
    cycle_offset: int


class ShiftAssignmentRead(AssignmentRead):
    # Null: a day off.
    shift: ShiftSummary | None
    work_mode: WorkMode | None


class ScheduleAssignmentList(ResponseSchema):
    """One for each employee, in the order they were named."""

    items: list[ScheduleAssignmentRead]


class ShiftAssignmentList(ResponseSchema):
    """One for each employee, in the order they were named."""

    items: list[ShiftAssignmentRead]
