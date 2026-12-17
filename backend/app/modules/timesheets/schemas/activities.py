"""Schemas for activity codes (D-109)."""

import uuid
from datetime import datetime
from typing import ClassVar

from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name


class ActivityCodeCreate(RequestSchema):
    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None


class ActivityCodeUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None


class ActivityCodeSummary(ResponseSchema):
    """An activity as an entry shows it."""

    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class ActivityCodeRead(ActivityCodeSummary):
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime
