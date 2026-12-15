"""Schemas for administering form definitions and their versions (D-090).

A version's fields are its `sections`, in the form language of `schemas/forms.py`.
"""

import uuid
from datetime import datetime
from typing import ClassVar

from pydantic import Field

from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import CODE_PATTERN
from app.modules.approvals.schemas.forms import FormSection
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name


class FormDefinitionCreate(RequestSchema):
    """At least one name is required. Creating a form also creates its first, empty draft."""

    code: str = Field(pattern=CODE_PATTERN, examples=["business_trip"])
    name_en: Name | None = None
    name_ar: Name | None = None


class FormDefinitionUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"active"})

    name_en: Name | None = None
    name_ar: Name | None = None
    active: bool | None = None


class FormDefinitionRead(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None
    active: bool
    version: int
    created_at: datetime
    updated_at: datetime


class FormVersionListItem(ResponseSchema):
    id: uuid.UUID
    form_definition_id: uuid.UUID
    version_no: int
    status: VersionStatus
    published_at: datetime | None
    published_by_id: uuid.UUID | None
    created_at: datetime


class FormVersionRead(FormVersionListItem):
    sections: list[FormSection]
