"""The columns of a file of products (Q-013, D-174): a row for each product.

Its specifications are typed values of their own, and are written on the product's form.
"""

import re
from collections.abc import Mapping
from enum import StrEnum
from typing import Final

from app.modules.inventory.models import Manufacturer, ProductCategory, UnitOfMeasure
from app.modules.inventory.services.imports.problems import ImportProblem
from app.shared.services.imports.cells import (
    CellError,
    Column,
    as_choice,
    as_code,
    as_word,
    by_field,
)

_ROUNDED: Final = re.compile(r"\d([.,]\d+)?E\+\d+", re.IGNORECASE)


class ProductColumn(StrEnum):
    """In the order the app suggests them."""

    KIND = "kind"
    NAME_EN = "name_en"
    NAME_AR = "name_ar"
    CATEGORY = "category"
    UNIT = "unit"
    MANUFACTURER = "manufacturer"
    BRAND = "brand"
    MODEL_NUMBER = "model_number"
    PART_NUMBER = "part_number"
    BARCODE = "barcode"
    TRACKING = "tracking"
    DESCRIPTION = "description"


def as_label(cell: str) -> str:
    """A number that is printed on the product, which a spreadsheet may have rounded."""
    if _ROUNDED.fullmatch(cell):
        raise CellError(ImportProblem.ROUNDED_NUMBER)
    return cell


REQUIRED_COLUMNS: Final = (ProductColumn.KIND, ProductColumn.CATEGORY, ProductColumn.UNIT)
COLUMNS: Final[Mapping[ProductColumn, Column]] = {
    ProductColumn.KIND: Column("kind", as_choice),
    ProductColumn.NAME_EN: Column("name_en"),
    ProductColumn.NAME_AR: Column("name_ar"),
    ProductColumn.CATEGORY: Column("category_id", as_code, ProductCategory),
    ProductColumn.UNIT: Column("unit_id", as_code, UnitOfMeasure),
    ProductColumn.MANUFACTURER: Column("manufacturer_id", as_code, Manufacturer),
    ProductColumn.BRAND: Column("brand"),
    ProductColumn.MODEL_NUMBER: Column("model_number"),
    ProductColumn.PART_NUMBER: Column("part_number", as_label),
    ProductColumn.BARCODE: Column("barcode", as_label),
    ProductColumn.TRACKING: Column("tracking", as_word),
    ProductColumn.DESCRIPTION: Column("description"),
}
# Where the service's problems go.
FIELDS: Final = by_field(COLUMNS)
