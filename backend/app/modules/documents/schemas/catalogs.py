"""Schemas for document categories and retention policies (D-092)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.documents.enums import RetentionAction
from app.modules.documents.models.catalogs import CODE_PATTERN, RETAIN_DAYS_RANGE
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name

type CatalogCode = Annotated[str, Field(pattern=CODE_PATTERN, examples=["contracts"])]
type RetainDays = Annotated[int, Field(ge=RETAIN_DAYS_RANGE[0], le=RETAIN_DAYS_RANGE[1])]


class CatalogSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class CategoryCreate(RequestSchema):
    """At least one name is required."""

    code: CatalogCode
    name_en: Name | None = None
    name_ar: Name | None = None
    retention_policy_id: uuid.UUID | None = None


class CategoryUpdate(UpdateSchema):
    """A new retention policy applies to new documents; existing ones keep theirs."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"active"})

    name_en: Name | None = None
    name_ar: Name | None = None
    retention_policy_id: uuid.UUID | None = None
    active: bool | None = None


class CategoryRead(CatalogSummary):
    retention_policy_id: uuid.UUID | None
    active: bool
    version: int
    created_at: datetime
    updated_at: datetime


class RetentionPolicyCreate(RequestSchema):
    """Kept for `retain_days` after the last upload; then `action`. The organization sets the
    periods: EMS ERP has none of its own, and claims no legal one."""

    code: CatalogCode
    name_en: Name | None = None
    name_ar: Name | None = None
    retain_days: RetainDays
    action: RetentionAction


class RetentionPolicyUpdate(UpdateSchema):
    """Changes apply to every document under the policy."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"retain_days", "action", "active"})

    name_en: Name | None = None
    name_ar: Name | None = None
    retain_days: RetainDays | None = None
    action: RetentionAction | None = None
    active: bool | None = None


class RetentionPolicySummary(CatalogSummary):
    retain_days: int
    action: RetentionAction


class RetentionPolicyRead(RetentionPolicySummary):
    active: bool
    version: int
    created_at: datetime
    updated_at: datetime
