"""Schemas for employment contracts (D-100). They carry no salary: that is payroll's (D-099)."""

import uuid
from datetime import date
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.employees.models.contracts import NOTICE_DAYS_RANGE
from app.modules.employees.models.reminders import REMIND_DAYS_DEFAULT
from app.modules.employees.schemas.background import PartRead
from app.modules.employees.schemas.employment_types import EmploymentTypeSummary
from app.modules.employees.schemas.shared import Papers, RemindDays
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import RegistrationNumber
from app.shared.schemas.files import FileRead

NoticeDays = Annotated[int, Field(ge=NOTICE_DAYS_RANGE[0], le=NOTICE_DAYS_RANGE[1])]

_ENDS_ON = "The last day as agreed. Null: open-ended"
_ENDED_ON = "The last day it was in force, where it ended before `ends_on`"


class ContractTerms(RequestSchema):
    employment_type_id: uuid.UUID
    reference: RegistrationNumber | None = Field(
        default=None, description="The number on the paper, if it has one"
    )
    ends_on: date | None = Field(default=None, description=_ENDS_ON)
    probation_ends_on: date | None = None
    notice_days: NoticeDays | None = None
    remind_days_before: RemindDays = REMIND_DAYS_DEFAULT
    file_ids: Papers = Field(default_factory=list)


class ContractCreate(ContractTerms):
    starts_on: date
    ended_on: date | None = Field(default=None, description=_ENDED_ON)


class ContractUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"employment_type_id", "starts_on", "remind_days_before", "file_ids"}
    )

    employment_type_id: uuid.UUID | None = None
    reference: RegistrationNumber | None = None
    starts_on: date | None = None
    ends_on: date | None = Field(default=None, description=_ENDS_ON)
    ended_on: date | None = Field(default=None, description=_ENDED_ON)
    probation_ends_on: date | None = None
    notice_days: NoticeDays | None = None
    remind_days_before: RemindDays | None = None
    file_ids: Papers | None = None


class ContractRead(PartRead):
    employment_type: EmploymentTypeSummary
    reference: str | None
    starts_on: date
    ends_on: date | None
    ended_on: date | None
    probation_ends_on: date | None
    notice_days: int | None
    remind_days_before: int = Field(
        description="How many days before the agreed end, and before the end of the probation, HR"
        " is reminded"
    )
    files: list[FileRead]


class ContractList(ResponseSchema):
    """Every contract of the employee, the latest first."""

    items: list[ContractRead]
