"""Schemas for an employee's qualifications, certificates, and earlier jobs (D-101)."""

import uuid
from datetime import date, datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.employees.enums import QualificationLevel
from app.modules.employees.models.background import COMPLETED_YEARS, SUMMARY_MAX_LENGTH
from app.modules.employees.models.reminders import REMIND_DAYS_DEFAULT
from app.modules.employees.schemas.shared import Papers, RemindDays
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name, RegistrationNumber
from app.shared.schemas.files import FileRead

CompletedYear = Annotated[int, Field(ge=COMPLETED_YEARS[0], le=COMPLETED_YEARS[1])]
Summary = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=SUMMARY_MAX_LENGTH)
]


class PartRead(ResponseSchema):
    """What every record that belongs to an employee answers with."""

    id: uuid.UUID
    employee_id: uuid.UUID
    version: int
    created_at: datetime
    updated_at: datetime


class QualificationCreate(RequestSchema):
    level: QualificationLevel
    title: Name = Field(description='As on the paper, such as "BSc in Electrical Engineering"')
    institution: Name | None = None
    completed_year: CompletedYear | None = None
    file_ids: Papers = Field(default_factory=list)


class QualificationUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"level", "title", "file_ids"})

    level: QualificationLevel | None = None
    title: Name | None = None
    institution: Name | None = None
    completed_year: CompletedYear | None = None
    file_ids: Papers | None = None


class QualificationRead(PartRead):
    level: QualificationLevel
    title: str
    institution: str | None
    completed_year: int | None
    files: list[FileRead]


class QualificationList(ResponseSchema):
    """The latest first; one without a year comes before them."""

    items: list[QualificationRead]


class CertificationCreate(RequestSchema):
    name: Name
    issuer: Name | None = None
    credential_number: RegistrationNumber | None = None
    issued_on: date | None = None
    expires_on: date | None = Field(default=None, description="Null: it doesn't expire")
    remind_days_before: RemindDays = REMIND_DAYS_DEFAULT
    file_ids: Papers = Field(default_factory=list)


class CertificationUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"name", "remind_days_before", "file_ids"})

    name: Name | None = None
    issuer: Name | None = None
    credential_number: RegistrationNumber | None = None
    issued_on: date | None = None
    expires_on: date | None = None
    remind_days_before: RemindDays | None = None
    file_ids: Papers | None = None


class CertificationRead(PartRead):
    name: str
    issuer: str | None
    credential_number: str | None
    issued_on: date | None
    expires_on: date | None
    remind_days_before: int
    files: list[FileRead]


class CertificationList(ResponseSchema):
    """The next to expire first, and last those that don't."""

    items: list[CertificationRead]


class ExperienceCreate(RequestSchema):
    employer: Name
    job_title: Name
    starts_on: date
    ends_on: date | None = None
    summary: Summary | None = None


class ExperienceUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"employer", "job_title", "starts_on"})

    employer: Name | None = None
    job_title: Name | None = None
    starts_on: date | None = None
    ends_on: date | None = None
    summary: Summary | None = None


class ExperienceRead(PartRead):
    employer: str
    job_title: str
    starts_on: date
    ends_on: date | None
    summary: str | None


class ExperienceList(ResponseSchema):
    """The latest first."""

    items: list[ExperienceRead]
