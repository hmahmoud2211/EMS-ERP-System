"""Schemas for the organization's list of specializations and skills, and for those an employee has
(D-101)."""

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.modules.employees.enums import SkillKind, SkillLevel
from app.modules.employees.schemas.background import PartRead
from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name


class SkillCreate(RequestSchema):
    """At least one name is required."""

    code: Code
    kind: SkillKind
    name_en: Name | None = None
    name_ar: Name | None = None


class SkillUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code", "kind"})

    code: Code | None = None
    kind: SkillKind | None = None
    name_en: Name | None = None
    name_ar: Name | None = None


class SkillSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    kind: SkillKind
    name_en: str | None
    name_ar: str | None


class SkillRead(SkillSummary):
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


_LEVEL = "Null: not rated"


class EmployeeSkillCreate(RequestSchema):
    skill_id: uuid.UUID
    level: SkillLevel | None = Field(default=None, description=_LEVEL)


class EmployeeSkillUpdate(UpdateSchema):
    """Another skill is another entry."""

    level: SkillLevel | None = Field(default=None, description=_LEVEL)


class EmployeeSkillRead(PartRead):
    skill: SkillSummary
    level: SkillLevel | None


class EmployeeSkillList(ResponseSchema):
    """In the order they were added."""

    items: list[EmployeeSkillRead]
