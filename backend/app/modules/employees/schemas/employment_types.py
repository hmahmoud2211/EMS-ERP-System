"""Schemas for employment types, the organization's own list (D-100)."""

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name

_END_DATE = "A contract of this type must name the day it ends"


class EmploymentTypeCreate(RequestSchema):
    """At least one name is required."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    requires_end_date: bool = Field(default=False, description=_END_DATE)


class EmploymentTypeUpdate(UpdateSchema):
    """Contracts that exist keep their terms, whatever the type requires from now on."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"code", "requires_end_date"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    requires_end_date: bool | None = Field(default=None, description=_END_DATE)


class EmploymentTypeSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class EmploymentTypeRead(EmploymentTypeSummary):
    requires_end_date: bool
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime
