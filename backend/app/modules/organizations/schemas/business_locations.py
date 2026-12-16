"""Schemas for business locations: where people work, for attendance (D-103)."""

import uuid
from decimal import Decimal
from typing import Annotated, ClassVar

from pydantic import Field

from app.modules.organizations.models import RADIUS_RANGE
from app.modules.organizations.schemas.common import BranchSummary, StructureRead
from app.shared.schemas.base import RequestSchema, UpdateSchema
from app.shared.schemas.fields import Address, Code, Name

# Decimal degrees (WGS 84), as a phone's map gives them. Six decimals are about ten centimeters.
Latitude = Annotated[Decimal, Field(ge=-90, le=90, decimal_places=6, examples=["30.044420"])]
Longitude = Annotated[Decimal, Field(ge=-180, le=180, decimal_places=6, examples=["31.235712"])]
Radius = Annotated[
    int,
    Field(
        ge=RADIUS_RANGE[0],
        le=RADIUS_RANGE[1],
        description="How far from the coordinates still counts as being there",
    ),
]


class BusinessLocationCreate(RequestSchema):
    """At least one name is required. The coordinates and the radius go together: send all three,
    or none for a place that check-ins aren't compared with."""

    code: Code
    name_en: Name | None = None
    name_ar: Name | None = None
    branch_id: uuid.UUID | None = Field(
        default=None, description="Null: no branch's own, such as a client's site"
    )
    address_line: Address | None = None
    latitude: Latitude | None = None
    longitude: Longitude | None = None
    radius_meters: Radius | None = None


class BusinessLocationUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: Code | None = None
    name_en: Name | None = None
    name_ar: Name | None = None
    branch_id: uuid.UUID | None = None
    address_line: Address | None = None
    latitude: Latitude | None = None
    longitude: Longitude | None = None
    radius_meters: Radius | None = None


class BusinessLocationRead(StructureRead):
    name_en: str | None
    name_ar: str | None
    branch: BranchSummary | None
    address_line: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    radius_meters: int | None
