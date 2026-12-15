"""Schemas for cost centers. Changing `parent_id` moves the cost center with its whole subtree."""

import uuid
from typing import ClassVar

from app.modules.organizations.schemas.common import CostCenterSummary, StructureRead
from app.shared.schemas.base import RequestSchema, UpdateSchema
from app.shared.schemas.fields import Code, Name


class CostCenterCreate(RequestSchema):
    """At least one name is required. Omit `parent_id` for one at the top."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    parent_id: uuid.UUID | None = None


class CostCenterUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    parent_id: uuid.UUID | None = None


class CostCenterRead(StructureRead):
    name_en: str | None
    name_ar: str | None
    parent: CostCenterSummary | None
