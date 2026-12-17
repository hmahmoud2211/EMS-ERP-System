"""Schemas for request types and the catalog requesters choose from (D-090)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.approvals.models import (
    CODE_PATTERN,
    DESCRIPTION_MAX_LENGTH,
    DISPLAY_ORDER_RANGE,
    GENERIC_REQUEST,
    ICON_PATTERN,
)
from app.modules.approvals.schemas.forms import FormSection
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name
from app.shared.services.approvables import ENTITY_TYPE_PATTERN

type Description = Annotated[str, Field(min_length=1, max_length=DESCRIPTION_MAX_LENGTH)]
type Icon = Annotated[str, Field(pattern=ICON_PATTERN, max_length=60, examples=["airplane"])]
type DisplayOrder = Annotated[int, Field(ge=DISPLAY_ORDER_RANGE[0], le=DISPLAY_ORDER_RANGE[1])]


class RequestTypeCreate(RequestSchema):
    """At least one name is required. A generic request type names its form; a module's own
    record type has none. The workflow must route the same entity type. With a `department_id`,
    only those who work in that department, or in one under it, can raise it."""

    code: str = Field(pattern=CODE_PATTERN, examples=["business_trip"])
    name_en: Name | None = None
    name_ar: Name | None = None
    description_en: Description | None = None
    description_ar: Description | None = None
    entity_type: str = Field(GENERIC_REQUEST, pattern=ENTITY_TYPE_PATTERN)
    form_definition_id: uuid.UUID | None = None
    workflow_definition_id: uuid.UUID
    department_id: uuid.UUID | None = None
    icon: Icon | None = None
    display_order: DisplayOrder = 0


class RequestTypeUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"workflow_definition_id", "display_order", "active"}
    )

    name_en: Name | None = None
    name_ar: Name | None = None
    description_en: Description | None = None
    description_ar: Description | None = None
    form_definition_id: uuid.UUID | None = None
    workflow_definition_id: uuid.UUID | None = None
    department_id: uuid.UUID | None = None
    icon: Icon | None = None
    display_order: DisplayOrder | None = None
    active: bool | None = None


class RequestTypeSummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None
    icon: str | None


class RequestTypeRead(RequestTypeSummary):
    description_en: str | None
    description_ar: str | None
    entity_type: str
    form_definition_id: uuid.UUID | None
    workflow_definition_id: uuid.UUID
    department_id: uuid.UUID | None
    display_order: int
    active: bool
    version: int
    created_at: datetime
    updated_at: datetime


class CatalogEntry(RequestTypeSummary):
    """A request type the caller may raise now: active, for them, with an active, published
    workflow, and for a generic request an active, published form."""

    description_en: str | None
    description_ar: str | None
    entity_type: str


class RequestCatalog(ResponseSchema):
    items: list[CatalogEntry]


class CatalogForm(CatalogEntry):
    """An entry with the form a new request is filled in with: the published version."""

    form_version_id: uuid.UUID
    sections: list[FormSection]
