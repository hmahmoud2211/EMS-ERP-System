"""Schemas for job positions. A position may belong to one department or to the organization."""

import uuid
from typing import Annotated, ClassVar

from pydantic import StringConstraints

from app.modules.organizations.schemas.common import DepartmentSummary, StructureRead
from app.shared.schemas.base import RequestSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name

Grade = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


class JobPositionCreate(RequestSchema):
    """At least one title is required."""

    code: Code
    title_en: Name | None = None
    title_ar: Name | None = None
    grade: Grade | None = None
    department_id: uuid.UUID | None = None


class JobPositionUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    title_en: Name | None = None
    title_ar: Name | None = None
    grade: Grade | None = None
    department_id: uuid.UUID | None = None


class JobPositionRead(StructureRead):
    title_en: str | None
    title_ar: str | None
    grade: str | None
    department: DepartmentSummary | None
