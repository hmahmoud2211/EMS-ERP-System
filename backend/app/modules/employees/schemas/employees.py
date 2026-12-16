"""Schemas for the full employee record, which HR maintains (`employees.view`, D-036)."""

import uuid
from datetime import date, datetime
from typing import ClassVar

from pydantic import Field

from app.modules.employees.enums import EmployeeStatus
from app.modules.organizations.interface import (
    BranchSummary,
    DepartmentSummary,
    JobPositionSummary,
    TeamSummary,
)
from app.shared.schemas.base import ActionRequest, RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, Email, Name, Phone

_PHOTO = "The caller's upload for `employees.photo`"


class EmployeeCreate(RequestSchema):
    """At least one name is required. The team and position must belong to the department."""

    employee_code: Code
    full_name_en: Name | None = None
    full_name_ar: Name | None = None
    work_email: Email | None = None
    work_phone: Phone | None = None
    branch_id: uuid.UUID
    department_id: uuid.UUID
    team_id: uuid.UUID | None = None
    job_position_id: uuid.UUID | None = None
    manager_employee_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = Field(default=None, description="The person's internal account")
    photo_file_id: uuid.UUID | None = Field(default=None, description=_PHOTO)
    is_department_head: bool = False
    is_team_lead: bool = False
    joined_on: date


class EmployeeUpdate(UpdateSchema):
    """Changing the department does not change the team, position, or manager: send them too."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {
            "employee_code",
            "branch_id",
            "department_id",
            "is_department_head",
            "is_team_lead",
            "joined_on",
        }
    )

    employee_code: Code | None = None
    full_name_en: Name | None = None
    full_name_ar: Name | None = None
    work_email: Email | None = None
    work_phone: Phone | None = None
    branch_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    team_id: uuid.UUID | None = None
    job_position_id: uuid.UUID | None = None
    manager_employee_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None
    photo_file_id: uuid.UUID | None = Field(default=None, description=_PHOTO)
    is_department_head: bool | None = None
    is_team_lead: bool | None = None
    joined_on: date | None = None


class EndEmploymentRequest(ActionRequest):
    """The last working day. It can't be before `joined_on`."""

    left_on: date


class EmployeeSummary(ResponseSchema):
    id: uuid.UUID
    employee_code: str
    full_name_en: str | None
    full_name_ar: str | None


class EmployeeListItem(EmployeeSummary):
    department: DepartmentSummary
    job_position: JobPositionSummary | None
    status: EmployeeStatus
    version: int


class EmployeeRead(EmployeeSummary):
    work_email: str | None
    work_phone: str | None
    branch: BranchSummary
    department: DepartmentSummary
    team: TeamSummary | None
    job_position: JobPositionSummary | None
    manager: EmployeeSummary | None
    user_id: uuid.UUID | None
    photo_file_id: uuid.UUID | None
    is_department_head: bool
    is_team_lead: bool
    joined_on: date
    left_on: date | None
    status: EmployeeStatus
    version: int
    created_at: datetime
    updated_at: datetime
