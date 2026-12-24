"""The module's models (DATABASE_SCHEMA §20)."""

from app.modules.inventory.models.catalogs import Manufacturer, ProductCategory, UnitOfMeasure
from app.modules.inventory.models.moves import STOCK_OPERATION, StockMove, StockOperation
from app.modules.inventory.models.products import PRODUCT, Product, ProductSpecification
from app.modules.inventory.models.stock import Lot, ProductCost, SerialNumber, StockQuant
from app.modules.inventory.models.warehouses import StorageLocation, Warehouse

__all__ = [
    "PRODUCT",
    "STOCK_OPERATION",
    "Lot",
    "Manufacturer",
    "Product",
    "ProductCategory",
    "ProductCost",
    "ProductSpecification",
    "SerialNumber",
    "StockMove",
    "StockOperation",
    "StockQuant",
    "StorageLocation",
    "UnitOfMeasure",
    "Warehouse",
]
