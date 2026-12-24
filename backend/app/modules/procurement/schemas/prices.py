"""Schemas for what suppliers ask for their products (D-166)."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, ClassVar, Final

from pydantic import Field

from app.modules.inventory.interface import NamedProduct
from app.modules.procurement.schemas.suppliers import DayCount, SupplierSummary
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import CurrencyCode, Day, ShortText
from app.shared.schemas.money import DecimalText, Money, PlainDecimal

# Far above any real one. A price times a quantity is still exact.
MAX_PRICE: Final = Decimal(10**12)
MAX_QUANTITY: Final = Decimal(10**9)

_UnitPrice = Annotated[DecimalText, Field(ge=0, le=MAX_PRICE, decimal_places=4)]
_MinQuantity = Annotated[DecimalText, Field(ge=0, le=MAX_QUANTITY, decimal_places=4)]


class SupplierPriceCreate(RequestSchema):
    supplier_id: uuid.UUID
    product_id: uuid.UUID
    supplier_part_number: ShortText | None = Field(
        default=None, description="What the supplier calls the product"
    )
    unit_price: _UnitPrice = Field(description="For one of the product's unit, before tax")
    currency_code: CurrencyCode
    min_quantity: _MinQuantity = Field(
        default=Decimal(0), description="From this quantity on. 0: whatever the quantity"
    )
    lead_time_days: DayCount | None = Field(
        default=None, description="Of this product. Null: as the supplier usually takes"
    )
    valid_from: Day
    valid_until: Day | None = Field(default=None, description="The last day. Null: for good")


class SupplierPriceUpdate(UpdateSchema):
    """Another supplier's, another product's, or in another currency is another price. For a new
    price from a day on, end this one the day before and add the next."""

    non_nullable: ClassVar[frozenset[str]] = frozenset({"unit_price", "min_quantity", "valid_from"})

    supplier_part_number: ShortText | None = None
    unit_price: _UnitPrice | None = None
    min_quantity: _MinQuantity | None = None
    lead_time_days: DayCount | None = None
    valid_from: Day | None = None
    valid_until: Day | None = None


class SupplierPriceRead(ResponseSchema):
    id: uuid.UUID
    supplier: SupplierSummary
    product: NamedProduct
    supplier_part_number: str | None
    unit_price: Money
    min_quantity: PlainDecimal
    lead_time_days: int | None
    valid_from: date
    valid_until: date | None
    version: int
    created_at: datetime
    updated_at: datetime
