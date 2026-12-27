"""Schemas for who works on a project (D-135)."""

import uuid
from datetime import datetime

from app.modules.employees.interface import EmployeeSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import ShortText


class ProjectMemberAdd(RequestSchema):
    employee_id: uuid.UUID
    role: ShortText | None = None


class ProjectMemberUpdate(UpdateSchema):
    role: ShortText | None = None


class ProjectMemberRead(ResponseSchema):
    id: uuid.UUID
    employee: EmployeeSummary
    role: str | None
    version: int
    created_at: datetime


class ProjectMembers(ResponseSchema):
    """All of them, in the order they joined. The manager isn't one unless added."""

    items: list[ProjectMemberRead]
