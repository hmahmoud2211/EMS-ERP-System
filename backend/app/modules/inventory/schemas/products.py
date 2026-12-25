"""Schemas for products and their specifications (D-161)."""

import uuid
from datetime import datetime
from typing import Annotated, ClassVar, Final

from pydantic import Field, StringConstraints

from app.modules.inventory.enums import ProductKind, Tracking
from app.modules.inventory.models.products import DESCRIPTION_MAX_LENGTH
from app.modules.inventory.schemas.catalogs import (
    ManufacturerSummary,
    ProductCategorySummary,
    UnitSummary,
)
from app.modules.organizations.interface import RecordStatus
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name, ShortText
from app.shared.schemas.money import DecimalText, PlainDecimal

MAX_SPECIFICATIONS: Final = 50

type ProductDescription = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH)
]
# Printable ASCII, which is what barcodes hold. Upper and lower case are two codes.
type Barcode = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=200, pattern=r"^[\x20-\x7E]+$"
    ),
]
type SpecificationText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)
]
type SpecificationNumber = Annotated[DecimalText, Field(max_digits=18, decimal_places=6)]
type NumberUnit = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)
]


class SpecificationWrite(RequestSchema):
    """At least one label, and exactly one value."""

    label_en: ShortText | None = None
    label_ar: ShortText | None = None
    text_value: SpecificationText | None = None
    number_value: SpecificationNumber | None = None
    yes_no_value: bool | None = None
    number_unit: NumberUnit | None = Field(
        default=None, description="Of a number only", examples=["bar"]
    )


class SpecificationRead(ResponseSchema):
    id: uuid.UUID
    label_en: str | None
    label_ar: str | None
    text_value: str | None
    number_value: PlainDecimal | None
    yes_no_value: bool | None
    number_unit: str | None


type Specifications = Annotated[
    list[SpecificationWrite],
    Field(max_length=MAX_SPECIFICATIONS, description="All of them, in their order"),
]


class _Details(RequestSchema):
    name_en: Name | None = None
    name_ar: Name | None = None
    manufacturer_id: uuid.UUID | None = None
    brand: ShortText | None = None
    model_number: ShortText | None = None
    part_number: ShortText | None = Field(
        default=None, description="The manufacturer's own. It has each only once"
    )
    barcode: Barcode | None = Field(
        default=None, description="As the scanner reads it, unique in the organization"
    )
    description: ProductDescription | None = None


class ProductCreate(_Details):
    """At least one name is required."""

    kind: ProductKind
    category_id: uuid.UUID
    unit_id: uuid.UUID
    tracking: Tracking = Field(
        default=Tracking.NONE, description="A service has none, and serial numbers need whole units"
    )
    specifications: Specifications = Field(default_factory=list)


class ProductUpdate(_Details, UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"kind", "category_id", "unit_id", "tracking", "specifications"}
    )

    kind: ProductKind | None = None
    category_id: uuid.UUID | None = None
    unit_id: uuid.UUID | None = None
    tracking: Tracking | None = None
    specifications: Specifications | None = None


class ProductSummary(ResponseSchema):
    id: uuid.UUID
    number: str
    kind: ProductKind
    name_en: str | None
    name_ar: str | None


class NamedProduct(ProductSummary):
    """As another module's record names it."""

    unit: UnitSummary
    tracking: Tracking = Field(
        description="Whether its stock is told apart by lot or serial numbers, which who receives "
        "it is asked for"
    )


class ProductListItem(ProductSummary):
    category: ProductCategorySummary
    unit: UnitSummary
    manufacturer: ManufacturerSummary | None
    brand: str | None
    model_number: str | None
    part_number: str | None
    barcode: str | None
    tracking: Tracking
    status: RecordStatus
    version: int
    created_at: datetime
    updated_at: datetime


class ProductRead(ProductListItem):
    description: str | None
    specifications: list[SpecificationRead]
    # Whether the caller may change it.
    can_manage: bool
