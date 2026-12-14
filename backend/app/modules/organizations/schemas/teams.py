"""Schemas for teams. Every team belongs to one department."""

import uuid
from typing import ClassVar

from app.modules.organizations.schemas.common import DepartmentSummary, StructureRead
from app.shared.schemas.base import RequestSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name


class TeamCreate(RequestSchema):
    """At least one name is required."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    department_id: uuid.UUID


class TeamUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code", "department_id"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    department_id: uuid.UUID | None = None


class TeamRead(StructureRead):
    name_en: str | None
    name_ar: str | None
    department: DepartmentSummary
