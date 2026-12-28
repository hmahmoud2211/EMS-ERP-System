"""Schemas for the types of projects (D-135)."""

import uuid
from datetime import datetime
from typing import ClassVar

from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name


class ProjectCategoryCreate(RequestSchema):
    """At least one name is required."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None


class ProjectCategoryUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None


class ProjectCategorySummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class ProjectCategoryRead(ProjectCategorySummary):
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime
