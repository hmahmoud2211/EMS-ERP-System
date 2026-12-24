"""Schemas for units of measure, manufacturers, and product categories (D-161)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.inventory.models.catalogs import DECIMAL_PLACES_RANGE
from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Code, CountryCode, Name

type Website = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, max_length=200, pattern=r"^(https?://)?[^\s/@]+\.[^\s@]+$"
    ),
]
_LOW, _HIGH = DECIMAL_PLACES_RANGE


class _EntryCreate(RequestSchema):
    """At least one name is required."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None


class _EntryUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None


class _EntrySummary(ResponseSchema):
    id: uuid.UUID
    code: str
    name_en: str | None
    name_ar: str | None


class _EntryRead(ResponseSchema):
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class UnitCreate(_EntryCreate):
    decimal_places: int = Field(
        default=0,
        ge=_LOW,
        le=_HIGH,
        description="How finely it is counted: 0 for whole pieces. It never changes",
    )


class UnitUpdate(_EntryUpdate):
    """Another number of decimal places is another unit."""


class UnitSummary(_EntrySummary):
    decimal_places: int


class UnitRead(UnitSummary, _EntryRead):
    pass


class ManufacturerCreate(_EntryCreate):
    country_code: CountryCode | None = None
    website: Website | None = None


class ManufacturerUpdate(_EntryUpdate):
    country_code: CountryCode | None = None
    website: Website | None = None


class ManufacturerSummary(_EntrySummary):
    pass


class ManufacturerRead(ManufacturerSummary, _EntryRead):
    country_code: str | None
    website: str | None


class ProductCategoryCreate(_EntryCreate):
    parent_id: uuid.UUID | None = Field(default=None, description="Null: at the top")


class ProductCategoryUpdate(_EntryUpdate):
    """Another `parent_id` moves the category with everything under it."""

    parent_id: uuid.UUID | None = None


class ProductCategorySummary(_EntrySummary):
    pass


class ProductCategoryRead(ProductCategorySummary, _EntryRead):
    parent_id: uuid.UUID | None
