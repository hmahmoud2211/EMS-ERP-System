"""Schemas for corrections of a day and for overtime (D-104)."""

import uuid
from datetime import date, datetime
from typing import Annotated, Final

from pydantic import AwareDatetime, Field, StringConstraints

from app.modules.approvals.interface import InstanceStatus, RecordApproval
from app.modules.attendance.enums import CorrectionOrigin, WorkMode
from app.modules.attendance.models.requests import OVERTIME_MINUTES_RANGE, REASON_MAX_LENGTH
from app.modules.attendance.schemas.days import AttendanceDay, StayRead
from app.modules.employees.interface import EmployeeSummary
from app.modules.organizations.interface import BusinessLocationSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day

MAX_STAYS: Final = 10

type Reason = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=REASON_MAX_LENGTH)
]
type RequestTypeId = Annotated[
    uuid.UUID | None,
    Field(
        description="One of the organization's request types for it. Not needed for the only one"
    ),
]
type OvertimeMinutes = Annotated[
    int, Field(ge=OVERTIME_MINUTES_RANGE[0], le=OVERTIME_MINUTES_RANGE[1])
]


class CorrectedStay(RequestSchema):
    check_in_at: AwareDatetime
    check_out_at: AwareDatetime
    work_mode: WorkMode = WorkMode.OFFICE
    business_location_id: uuid.UUID | None = Field(default=None, description="Not for remote work")


type CorrectedStays = Annotated[
    list[CorrectedStay],
    Field(
        max_length=MAX_STAYS,
        description="All the day should have, in order of time, in place of what it has. Empty:"
        " they weren't there",
    ),
]


class AttendanceCorrectionCreate(RequestSchema):
    work_date: Day
    stays: CorrectedStays
    reason: Reason
    request_type_id: RequestTypeId = None


class AttendanceCorrectionResubmit(ActionRequest):
    stays: CorrectedStays
    reason: Reason


class AttendanceEntryCreate(RequestSchema):
    employee_id: uuid.UUID
    work_date: Day
    stays: CorrectedStays
    reason: Reason


class OvertimeRequestCreate(RequestSchema):
    work_date: Day = Field(description="Passed, or to come")
    minutes: OvertimeMinutes
    reason: Reason
    request_type_id: RequestTypeId = None


class OvertimeRequestResubmit(ActionRequest):
    minutes: OvertimeMinutes
    reason: Reason


class AttendanceRequestCancel(ActionRequest):
    comment: Reason | None = None


class CorrectedStayRead(ResponseSchema):
    check_in_at: datetime
    check_out_at: datetime
    work_mode: WorkMode
    business_location: BusinessLocationSummary | None


class AttendanceRequestItem(ResponseSchema):
    id: uuid.UUID
    employee: EmployeeSummary
    work_date: date
    reason: str
    status: InstanceStatus
    decided_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class AttendanceCorrectionListItem(AttendanceRequestItem):
    # Null for what HR entered, which nobody has to approve.
    number: str | None
    origin: CorrectionOrigin
    stays: list[CorrectedStayRead]


class AttendanceCorrectionRead(AttendanceCorrectionListItem):
    # The day as it is recorded now. Null: they aren't employed that day any more.
    day: AttendanceDay | None
    # What the day had before, once the correction has taken its place.
    replaced_stays: list[StayRead]
    approval: RecordApproval | None


class OvertimeRequestListItem(AttendanceRequestItem):
    number: str
    minutes: int


class OvertimeRequestRead(OvertimeRequestListItem):
    # As it is recorded now, with what was worked beyond the plan.
    day: AttendanceDay | None
    approval: RecordApproval | None
