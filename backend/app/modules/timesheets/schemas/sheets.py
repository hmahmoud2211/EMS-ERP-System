"""Schemas for timesheets and their entries (D-109)."""

import uuid
from datetime import date, datetime
from typing import Annotated, Final

from pydantic import Field, StringConstraints

from app.modules.approvals.interface import RecordApproval
from app.modules.employees.interface import EmployeeSummary
from app.modules.organizations.interface import CostCenterSummary
from app.modules.timesheets.enums import TimesheetStatus
from app.modules.timesheets.models.sheets import (
    MINUTES_IN_A_DAY,
    NOTE_MAX_LENGTH,
    REASON_MAX_LENGTH,
)
from app.modules.timesheets.schemas.activities import ActivityCodeSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day

MAX_ENTRIES: Final = 100

type Reason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=REASON_MAX_LENGTH)
]
type Note = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NOTE_MAX_LENGTH)
]


class TimesheetEntryWrite(RequestSchema):
    work_date: Day = Field(description="A day of the week, today at the latest")
    activity_code_id: uuid.UUID
    cost_center_id: uuid.UUID | None = Field(
        default=None, description="Who it is charged to. Null: the employee's own department's"
    )
    minutes: Annotated[int, Field(ge=1, le=MINUTES_IN_A_DAY)]
    note: Note | None = None


class TimesheetSave(RequestSchema):
    version: Annotated[
        int | None,
        Field(ge=1, description="The version the client last read. Null: the week had no sheet"),
    ] = None
    entries: Annotated[
        list[TimesheetEntryWrite],
        Field(max_length=MAX_ENTRIES, description="All of the week, in place of what it had"),
    ]


class TimesheetSubmit(ActionRequest):
    request_type_id: uuid.UUID | None = Field(
        default=None,
        description="One of the organization's request types for it. Not needed for the only one,"
        " nor for a sheet that was returned",
    )


class TimesheetWithdraw(ActionRequest):
    comment: Reason | None = None


class TimesheetReopen(ActionRequest):
    reason: Reason


class TimesheetEntryRead(ResponseSchema):
    work_date: date
    activity_code: ActivityCodeSummary
    cost_center: CostCenterSummary | None
    minutes: int
    note: str | None


class TimesheetSummary(ResponseSchema):
    """Where somebody's week stands."""

    id: uuid.UUID
    # Null until it is sent for the first time.
    number: str | None
    status: TimesheetStatus
    minutes: int


class TimesheetListItem(TimesheetSummary):
    employee: EmployeeSummary
    week_starts_on: date
    week_ends_on: date
    decided_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class TimesheetRead(TimesheetListItem):
    entries: list[TimesheetEntryRead]
    # Why it was opened again after it was approved, until it is sent once more.
    reopen_reason: str | None
    approval: RecordApproval | None


class OwnWeekRead(ResponseSchema):
    starts_on: date
    ends_on: date
    # The sheet's, to save the next change with. Null while there is none.
    version: int | None
    # Whether entries can be saved: not while it is being decided, nor once it is approved, nor for
    # a week to come.
    can_change: bool
    # Null until anything is entered.
    timesheet: TimesheetRead | None


class TimesheetBoardItem(ResponseSchema):
    employee: EmployeeSummary
    # Null: they haven't sent one. A draft isn't anybody else's business.
    timesheet: TimesheetSummary | None
