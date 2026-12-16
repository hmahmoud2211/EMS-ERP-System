"""Schemas for employment contracts (D-100). They carry no salary: that is payroll's (D-099)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.employees.models.contracts import NOTICE_DAYS_RANGE
from app.modules.employees.schemas.employment_types import EmploymentTypeSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import RegistrationNumber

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


class ContractCreate(ContractTerms):
    starts_on: date
    ended_on: date | None = Field(default=None, description=_ENDED_ON)


class ContractUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"employment_type_id", "starts_on"})

    employment_type_id: uuid.UUID | None = None
    reference: RegistrationNumber | None = None
    starts_on: date | None = None
    ends_on: date | None = Field(default=None, description=_ENDS_ON)
    ended_on: date | None = Field(default=None, description=_ENDED_ON)
    probation_ends_on: date | None = None
    notice_days: NoticeDays | None = None


class ContractRead(ResponseSchema):
    id: uuid.UUID
    employee_id: uuid.UUID
    employment_type: EmploymentTypeSummary
    reference: str | None
    starts_on: date
    ends_on: date | None
    ended_on: date | None
    probation_ends_on: date | None
    notice_days: int | None
    version: int
    created_at: datetime
    updated_at: datetime


class ContractList(ResponseSchema):
    """Every contract of the employee, the latest first."""

    items: list[ContractRead]
