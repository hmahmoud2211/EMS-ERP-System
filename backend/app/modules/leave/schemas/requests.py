"""Schemas for leave: asked for, entered by HR, or looked at before it is either (D-107)."""

import uuid
from datetime import date, datetime
from typing import Annotated

from pydantic import Field

from app.modules.approvals.interface import InstanceStatus, RecordApproval
from app.modules.attendance.interface import DayPart
from app.modules.employees.interface import EmployeeSummary
from app.modules.leave.enums import LeaveOrigin
from app.modules.leave.schemas.shared import Days, Reason
from app.modules.leave.schemas.types import LeaveTypeSummary
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema
from app.shared.schemas.fields import Day
from app.shared.schemas.files import FileRead, PaperIds

Documents = Annotated[
    PaperIds, Field(description="The caller's uploads for `leave.document`, or those it has")
]


class LeaveAsked(RequestSchema):
    """The days of a leave. A half day of one day only is either of the two."""

    leave_type_id: uuid.UUID
    starts_on: Day
    ends_on: Day
    starts_midday: bool = Field(default=False, description="The first day is worked until midday")
    ends_midday: bool = Field(default=False, description="The last day is worked from midday on")


class LeaveRequestCreate(LeaveAsked):
    reason: Reason | None = None
    file_ids: Documents = Field(default_factory=list)
    request_type_id: uuid.UUID | None = Field(
        default=None,
        description="One of the organization's request types for it. Not needed for the only one",
    )


class LeavePreviewRequest(LeaveAsked):
    has_document: bool = Field(default=False, description="One will be sent with it")
    leave_request_id: uuid.UUID | None = Field(
        default=None, description="One's own returned request, when this is to take its place"
    )


class LeaveRequestResubmit(LeaveAsked, ActionRequest):
    reason: Reason | None = None
    file_ids: Documents = Field(default_factory=list)


class LeaveRequestCancel(ActionRequest):
    reason: Reason | None = Field(
        default=None, description="Needed from HR, who cancels somebody else's leave"
    )


class LeaveDocumentsAdd(ActionRequest):
    file_ids: Annotated[
        PaperIds, Field(min_length=1, description="The caller's uploads for `leave.document`")
    ]


class LeaveEntryCreate(LeaveAsked):
    employee_id: uuid.UUID
    reason: Reason
    file_ids: Documents = Field(default_factory=list)


class LeaveDayRead(ResponseSchema):
    leave_date: date
    part: DayPart
    days: Days


class LeaveEffect(ResponseSchema):
    """What a leave does to a balance, with everything that is approved or still to be decided."""

    leave_type: LeaveTypeSummary
    # Its first day in a leave year: one that lasts into the next takes from both.
    effective_on: date
    before: Days
    days: Days
    after: Days


class LeaveRefusal(ResponseSchema):
    """Why it would be refused: the error that sending it gives."""

    code: str
    message: str
    field: str | None
    # Such as `min`, the first day it could begin.
    params: dict[str, str]


class LeavePreview(ResponseSchema):
    days: Days
    counted_days: list[LeaveDayRead]
    effects: list[LeaveEffect]
    refusal: LeaveRefusal | None


class LeaveRequestListItem(ResponseSchema):
    id: uuid.UUID
    number: str
    origin: LeaveOrigin
    employee: EmployeeSummary
    leave_type: LeaveTypeSummary
    starts_on: date
    ends_on: date
    starts_midday: bool
    ends_midday: bool
    days: Days
    status: InstanceStatus
    decided_at: datetime | None
    cancelled_at: datetime | None
    version: int
    created_at: datetime
    updated_at: datetime


class LeaveConfidential(ResponseSchema):
    """What may be medical."""

    reason: str | None
    cancel_reason: str | None
    files: list[FileRead]


class LeaveRequestRead(LeaveRequestListItem):
    counted_days: list[LeaveDayRead]
    # For the employee, for whoever is asked to approve it, and with `leave.documents.view`. Null
    # for anyone else.
    confidential: LeaveConfidential | None
    approval: RecordApproval | None


class LeaveCalendarEntry(ResponseSchema):
    """Who is away, and when: never what for."""

    id: uuid.UUID
    employee: EmployeeSummary
    starts_on: date
    ends_on: date
    starts_midday: bool
    ends_midday: bool
    # Approved, or still to be decided.
    status: InstanceStatus
