"""Schemas for leave policies: the rules of a type, from one day to another (D-107)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar, Final

from pydantic import Field

from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.models.types import CARRYOVER_MONTHS_RANGE, DAYS_RANGE, MONTHS_RANGE
from app.modules.leave.schemas.shared import Days, DaysText
from app.modules.leave.schemas.types import LeaveTypeSummary
from app.modules.organizations.interface import BranchSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Day

MAX_STEPS: Final = 10
_MAX_BACKDATED: Final = 365

Months = Annotated[int, Field(ge=MONTHS_RANGE[0], le=MONTHS_RANGE[1])]
WholeDays = Annotated[int, Field(ge=DAYS_RANGE[0], le=DAYS_RANGE[1])]
BackdatedDays = Annotated[int, Field(ge=0, le=_MAX_BACKDATED)]
CarriedMonths = Annotated[int, Field(ge=CARRYOVER_MONTHS_RANGE[0], le=CARRYOVER_MONTHS_RANGE[1])]

_ENDS: Final = "The last day. Null: until another policy takes its place"
_STEPS: Final = "How many days a year, from so many months of service on. The first is from 0"
_CARRIED: Final = "What the next leave year begins with at most. Null: all that is left"
_LAPSES: Final = "How many months into it that can be used. Null: all of it"
_NOTICE: Final = "How many days ahead it is asked for"
_BACKDATED: Final = "How many days after it began it may still be asked for. Not with a notice"
_LONGEST: Final = "Of one leave. Null: no limit of its own"
_AVAILABLE: Final = "Only whoever has worked for this many months may take it"
_DOCUMENT: Final = "Leave of more days than this needs a document. Null: none does"


class LeavePolicyStepSent(RequestSchema):
    after_months: Months
    days: DaysText


Steps = Annotated[list[LeavePolicyStepSent], Field(max_length=MAX_STEPS, description=_STEPS)]


class LeavePolicyCreate(RequestSchema):
    """What gives days, `accrual`, `steps`, and the carryover, is for a type with a balance."""

    leave_type_id: uuid.UUID
    branch_id: uuid.UUID | None = Field(
        default=None, description="Null: for every branch without its own"
    )
    starts_on: Day
    ends_on: Day | None = Field(default=None, description=_ENDS)
    accrual: LeaveAccrual | None = None
    steps: Steps = Field(default_factory=list)
    carryover_max_days: DaysText | None = Field(default=None, description=_CARRIED)
    carryover_expires_after_months: CarriedMonths | None = Field(default=None, description=_LAPSES)
    notice_days: WholeDays = Field(default=0, description=_NOTICE)
    backdated_days: BackdatedDays = Field(default=0, description=_BACKDATED)
    max_days_per_request: DaysText | None = Field(default=None, gt=0, description=_LONGEST)
    available_after_months: Months = Field(default=0, description=_AVAILABLE)
    document_after_days: WholeDays | None = Field(default=None, description=_DOCUMENT)


class LeavePolicyUpdate(UpdateSchema):
    """One that was in force before the current leave year can only be given a last day."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"starts_on", "steps", "notice_days", "backdated_days", "available_after_months"}
    )

    starts_on: Day | None = None
    ends_on: Day | None = Field(default=None, description=_ENDS)
    accrual: LeaveAccrual | None = None
    steps: Steps | None = None
    carryover_max_days: DaysText | None = Field(default=None, description=_CARRIED)
    carryover_expires_after_months: CarriedMonths | None = Field(default=None, description=_LAPSES)
    notice_days: WholeDays | None = Field(default=None, description=_NOTICE)
    backdated_days: BackdatedDays | None = Field(default=None, description=_BACKDATED)
    max_days_per_request: DaysText | None = Field(default=None, gt=0, description=_LONGEST)
    available_after_months: Months | None = Field(default=None, description=_AVAILABLE)
    document_after_days: WholeDays | None = Field(default=None, description=_DOCUMENT)


class LeavePolicyStepRead(ResponseSchema):
    after_months: int
    days: Days


class LeavePolicyRead(ResponseSchema):
    id: uuid.UUID
    leave_type: LeaveTypeSummary
    branch: BranchSummary | None
    starts_on: date
    ends_on: date | None
    accrual: LeaveAccrual | None
    steps: list[LeavePolicyStepRead]
    carryover_max_days: Days | None
    carryover_expires_after_months: int | None
    notice_days: int
    backdated_days: int
    max_days_per_request: Days | None
    available_after_months: int
    document_after_days: int | None
    version: int
    created_at: datetime
    updated_at: datetime
