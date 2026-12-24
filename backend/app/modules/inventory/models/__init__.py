"""The module's models (DATABASE_SCHEMA §20)."""

from app.modules.inventory.models.catalogs import Manufacturer, ProductCategory, UnitOfMeasure
from app.modules.inventory.models.products import PRODUCT, Product, ProductSpecification

__all__ = [
    "PRODUCT",
    "Manufacturer",
    "Product",
    "ProductCategory",
    "ProductSpecification",
    "UnitOfMeasure",
]
