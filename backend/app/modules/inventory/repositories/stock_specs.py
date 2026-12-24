"""List-endpoint specifications of warehouses and stock (API_CONVENTIONS §6, D-162)."""

from typing import Final

from app.modules.inventory.enums import MoveKind, SerialStatus
from app.modules.inventory.models import (
    Lot,
    Product,
    SerialNumber,
    StockMove,
    StockOperation,
    StockQuant,
    StorageLocation,
    Warehouse,
)
from app.modules.organizations.interface import RecordStatus
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STRING, _CHOICE, _UUID, _DATE, _DATETIME = (
    FieldType.STRING,
    FieldType.CHOICE,
    FieldType.UUID,
    FieldType.DATE,
    FieldType.DATETIME,
)
_STATUSES: Final = tuple(RecordStatus)

WAREHOUSE_SPEC: Final = QuerySpec(
    tiebreaker=Warehouse.id,
    default_sort=("code",),
    filters=(
        FilterField("status", Warehouse.status, _CHOICE, choices=_STATUSES),
        FilterField("branch_id", Warehouse.branch_id, _UUID),
    ),
    sorts=(
        SortField("code", Warehouse.code, _STRING),
        SortField("name_en", Warehouse.name_en, _STRING, nullable=True),
        SortField("name_ar", Warehouse.name_ar, _STRING, nullable=True),
    ),
    search_columns=(Warehouse.code, Warehouse.name_en, Warehouse.name_ar),
)
LOCATION_SPEC: Final = QuerySpec(
    tiebreaker=StorageLocation.id,
    default_sort=("code",),
    filters=(
        FilterField("status", StorageLocation.status, _CHOICE, choices=_STATUSES),
        FilterField("warehouse_id", StorageLocation.warehouse_id, _UUID),
    ),
    sorts=(SortField("code", StorageLocation.code, _STRING),),
    search_columns=(StorageLocation.code, StorageLocation.name_en, StorageLocation.name_ar),
)
# Joined with the bin and the product (`services/stock.py`).
ON_HAND_SPEC: Final = QuerySpec(
    tiebreaker=StockQuant.id,
    default_sort=("product_number", "location_code"),
    filters=(
        FilterField("product_id", StockQuant.product_id, _UUID),
        FilterField("warehouse_id", StorageLocation.warehouse_id, _UUID),
        FilterField("location_id", StockQuant.location_id, _UUID),
        FilterField("lot_id", StockQuant.lot_id, _UUID, nullable=True),
        FilterField("category_id", Product.category_id, _UUID),
    ),
    sorts=(
        SortField("product_number", Product.number, _STRING),
        SortField("location_code", StorageLocation.code, _STRING),
    ),
    search_columns=(Product.number, Product.name_en, Product.name_ar, Product.part_number),
    allow_total=True,
)
OPERATION_SPEC: Final = QuerySpec(
    tiebreaker=StockOperation.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("kind", StockOperation.kind, _CHOICE, choices=tuple(MoveKind)),
        FilterField("warehouse_id", StockOperation.warehouse_id, _UUID),
        FilterField("to_warehouse_id", StockOperation.to_warehouse_id, _UUID, nullable=True),
        FilterField("created_at", StockOperation.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", StockOperation.created_at, _DATETIME),
        SortField("number", StockOperation.number, _STRING),
    ),
    search_columns=(StockOperation.number, StockOperation.note),
)
# Joined with the operation (`services/stock.py`).
MOVE_SPEC: Final = QuerySpec(
    tiebreaker=StockMove.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("kind", StockMove.kind, _CHOICE, choices=tuple(MoveKind)),
        FilterField("product_id", StockMove.product_id, _UUID),
        FilterField("lot_id", StockMove.lot_id, _UUID, nullable=True),
        FilterField("serial_id", StockMove.serial_id, _UUID, nullable=True),
        FilterField("operation_id", StockMove.operation_id, _UUID),
        FilterField("warehouse_id", StockOperation.warehouse_id, _UUID),
        FilterField("to_warehouse_id", StockOperation.to_warehouse_id, _UUID, nullable=True),
        FilterField("from_location_id", StockMove.from_location_id, _UUID, nullable=True),
        FilterField("to_location_id", StockMove.to_location_id, _UUID, nullable=True),
        FilterField("created_at", StockMove.created_at, _DATETIME),
    ),
    sorts=(SortField("created_at", StockMove.created_at, _DATETIME),),
)
LOT_SPEC: Final = QuerySpec(
    tiebreaker=Lot.id,
    default_sort=("number",),
    filters=(
        FilterField("product_id", Lot.product_id, _UUID),
        FilterField("expires_on", Lot.expires_on, _DATE, nullable=True),
    ),
    sorts=(
        SortField("number", Lot.number, _STRING),
        SortField("expires_on", Lot.expires_on, _DATE, nullable=True),
    ),
    search_columns=(Lot.number,),
)
SERIAL_SPEC: Final = QuerySpec(
    tiebreaker=SerialNumber.id,
    default_sort=("number",),
    filters=(
        FilterField("product_id", SerialNumber.product_id, _UUID),
        FilterField("status", SerialNumber.status, _CHOICE, choices=tuple(SerialStatus)),
    ),
    sorts=(SortField("number", SerialNumber.number, _STRING),),
    search_columns=(SerialNumber.number,),
)
