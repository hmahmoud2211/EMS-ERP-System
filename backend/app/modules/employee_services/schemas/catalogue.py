"""Schemas for the services employees can ask for (D-111)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.approvals.interface import RequestTypeSummary
from app.modules.employee_services.enums import ServiceCategory
from app.modules.employee_services.models.catalogue import TARGET_DAYS_RANGE
from app.modules.organizations.interface import DepartmentSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema

type TargetDays = Annotated[
    int,
    Field(
        ge=TARGET_DAYS_RANGE[0],
        le=TARGET_DAYS_RANGE[1],
        description="Calendar days from the approval. None promises no date",
    ),
]


class EmployeeServiceCreate(RequestSchema):
    """A generic request type, whose approved requests the department then does."""

    request_type_id: uuid.UUID
    category: ServiceCategory
    department_id: uuid.UUID
    target_days: TargetDays | None = None


class EmployeeServiceUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"category", "department_id", "active"})

    category: ServiceCategory | None = None
    department_id: uuid.UUID | None = None
    target_days: TargetDays | None = None
    active: bool | None = None


class EmployeeServiceSummary(ResponseSchema):
    """Its name is its request type's."""

    id: uuid.UUID
    category: ServiceCategory
    request_type: RequestTypeSummary


class OfferedService(EmployeeServiceSummary):
    """One that the caller can ask for now, with its request type."""

    target_days: int | None


class OfferedServices(ResponseSchema):
    items: list[OfferedService]


class EmployeeServiceRead(OfferedService):
    department: DepartmentSummary
    active: bool
    version: int
    created_at: datetime
    updated_at: datetime
