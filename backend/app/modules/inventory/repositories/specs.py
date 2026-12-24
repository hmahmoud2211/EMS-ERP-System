"""List-endpoint specifications of the inventory module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.inventory.enums import ProductKind, Tracking
from app.modules.inventory.models import Manufacturer, Product, ProductCategory, UnitOfMeasure
from app.modules.inventory.models.catalogs import CatalogEntry
from app.modules.organizations.interface import RecordStatus
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STRING, _CHOICE, _UUID, _DATETIME = (
    FieldType.STRING,
    FieldType.CHOICE,
    FieldType.UUID,
    FieldType.DATETIME,
)


def _catalog_spec(model: type[CatalogEntry], *filters: FilterField) -> QuerySpec:
    return QuerySpec(
        tiebreaker=model.id,
        default_sort=("code",),
        filters=(
            FilterField("status", model.status, _CHOICE, choices=tuple(RecordStatus)),
            *filters,
        ),
        sorts=(
            SortField("code", model.code, _STRING),
            SortField("name_en", model.name_en, _STRING, nullable=True),
            SortField("name_ar", model.name_ar, _STRING, nullable=True),
        ),
        search_columns=(model.code, model.name_en, model.name_ar),
    )


UNIT_SPEC: Final = _catalog_spec(UnitOfMeasure)
MANUFACTURER_SPEC: Final = _catalog_spec(Manufacturer)
# `parent_id__isnull=true` lists the ones at the top.
CATEGORY_SPEC: Final = _catalog_spec(
    ProductCategory, FilterField("parent_id", ProductCategory.parent_id, _UUID, nullable=True)
)

# What the scanner read is looked up by `/products/by-barcode`: a filter would split it at commas.
PRODUCT_SPEC: Final = QuerySpec(
    tiebreaker=Product.id,
    default_sort=("number",),
    filters=(
        FilterField("status", Product.status, _CHOICE, choices=tuple(RecordStatus)),
        FilterField("kind", Product.kind, _CHOICE, choices=tuple(ProductKind)),
        FilterField("tracking", Product.tracking, _CHOICE, choices=tuple(Tracking)),
        FilterField("category_id", Product.category_id, _UUID),
        FilterField("manufacturer_id", Product.manufacturer_id, _UUID, nullable=True),
        FilterField("created_at", Product.created_at, _DATETIME),
    ),
    sorts=(
        SortField("number", Product.number, _STRING),
        SortField("name_en", Product.name_en, _STRING, nullable=True),
        SortField("name_ar", Product.name_ar, _STRING, nullable=True),
        SortField("created_at", Product.created_at, _DATETIME),
        SortField("updated_at", Product.updated_at, _DATETIME),
    ),
    search_columns=(
        *(Product.number, Product.name_en, Product.name_ar, Product.brand),
        *(Product.model_number, Product.part_number, Product.barcode),
    ),
    allow_total=True,
)
