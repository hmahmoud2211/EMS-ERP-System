"""Schemas for the bill of quantities of the current revision (D-126).

Costs come and go only with `sales.quotations.cost_view` over the quotation's owner: without it,
`unit_cost` and `cost_amount` are left out of responses, and a request that sends a cost is
refused.
"""

import uuid
from typing import Annotated, ClassVar

from pydantic import Field, StringConstraints

from app.modules.inventory.interface import ProductSummary
from app.modules.sales.enums import LineKind
from app.modules.sales.models.boq import DESCRIPTION_MAX_LENGTH, UNIT_MAX_LENGTH
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Name
from app.shared.schemas.money import DecimalText, PlainDecimal

type Description = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=DESCRIPTION_MAX_LENGTH),
]
type Unit = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=UNIT_MAX_LENGTH)
]
type Quantity = Annotated[DecimalText, Field(gt=0, max_digits=18, decimal_places=4)]
type UnitAmount = Annotated[DecimalText, Field(ge=0, max_digits=19, decimal_places=4)]
type BillPosition = Annotated[int, Field(ge=1, description="From 1. By default the last")]


class SectionCreate(RequestSchema):
    title: Name
    position: BillPosition | None = None


class SectionUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"title", "position"})

    title: Name | None = None
    position: BillPosition | None = None


class LineCreate(RequestSchema):
    section_id: uuid.UUID
    kind: LineKind
    product_id: uuid.UUID | None = Field(
        default=None,
        description="One of the catalogue. The description and the unit stay the line's",
    )
    description: Description
    unit: Unit
    quantity: Quantity
    unit_price: UnitAmount
    unit_cost: UnitAmount | None = Field(
        default=None, description="Only with `sales.quotations.cost_view`"
    )
    position: BillPosition | None = Field(default=None, description="Within its section")


class LineUpdate(UpdateSchema):
    """`section_id` moves it to the end of another section, unless `position` says where."""

    non_nullable: ClassVar[frozenset[str]] = frozenset(
        {"section_id", "kind", "description", "unit", "quantity", "unit_price", "position"}
    )

    section_id: uuid.UUID | None = None
    kind: LineKind | None = None
    product_id: uuid.UUID | None = None
    description: Description | None = None
    unit: Unit | None = None
    quantity: Quantity | None = None
    unit_price: UnitAmount | None = None
    unit_cost: UnitAmount | None = Field(
        default=None, description="Only with `sales.quotations.cost_view`"
    )
    position: BillPosition | None = None


class LineRead(ResponseSchema):
    id: uuid.UUID
    section_id: uuid.UUID
    position: int
    kind: LineKind
    product: ProductSummary | None
    description: str
    unit: str
    quantity: PlainDecimal
    unit_price: PlainDecimal
    amount: PlainDecimal
    # Left out without `sales.quotations.cost_view`.
    unit_cost: PlainDecimal | None = None
    cost_amount: PlainDecimal | None = None
    version: int


class SectionRead(ResponseSchema):
    id: uuid.UUID
    position: int
    title: str
    subtotal: PlainDecimal = Field(description="Its lines' amounts")
    lines: list[LineRead]
    version: int


COST_FIELDS: frozenset[str] = frozenset({"unit_cost", "cost_amount"})
