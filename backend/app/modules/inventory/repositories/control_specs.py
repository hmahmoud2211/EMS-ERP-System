"""List-endpoint specifications of reservations, adjustments, exceptions, counts, and reorder rules
(API_CONVENTIONS §6, D-163)."""

from typing import Final

from app.modules.inventory.enums import (
    AdjustmentReason,
    CountStatus,
    ReservationStatus,
)
from app.modules.inventory.models import (
    InventoryCount,
    InventoryCountLine,
    NegativeStockException,
    Product,
    ReorderRule,
    StockAdjustment,
    StockReservation,
    StorageLocation,
)
from app.shared.models.second_person import DecisionStatus
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STRING, _CHOICE, _UUID, _DATETIME = (
    FieldType.STRING,
    FieldType.CHOICE,
    FieldType.UUID,
    FieldType.DATETIME,
)

# Joined with the bin, for its warehouse.
RESERVATION_SPEC: Final = QuerySpec(
    tiebreaker=StockReservation.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", StockReservation.status, _CHOICE, choices=tuple(ReservationStatus)),
        FilterField("product_id", StockReservation.product_id, _UUID),
        FilterField("location_id", StockReservation.location_id, _UUID),
        FilterField("warehouse_id", StorageLocation.warehouse_id, _UUID),
        FilterField("source_type", StockReservation.source_type, _STRING, nullable=True),
        FilterField("source_id", StockReservation.source_id, _UUID, nullable=True),
    ),
    sorts=(SortField("created_at", StockReservation.created_at, _DATETIME),),
    search_columns=(StockReservation.note,),
)
ADJUSTMENT_SPEC: Final = QuerySpec(
    tiebreaker=StockAdjustment.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", StockAdjustment.status, _CHOICE, choices=tuple(DecisionStatus)),
        FilterField("reason", StockAdjustment.reason, _CHOICE, choices=tuple(AdjustmentReason)),
        FilterField("warehouse_id", StockAdjustment.warehouse_id, _UUID),
        FilterField("requested_by_id", StockAdjustment.requested_by_id, _UUID),
        FilterField("count_id", StockAdjustment.count_id, _UUID, nullable=True),
        FilterField("created_at", StockAdjustment.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", StockAdjustment.created_at, _DATETIME),
        SortField("number", StockAdjustment.number, _STRING),
    ),
    search_columns=(StockAdjustment.number, StockAdjustment.note),
)
# Joined with the bin, for its warehouse.
EXCEPTION_SPEC: Final = QuerySpec(
    tiebreaker=NegativeStockException.id,
    default_sort=("-created_at",),
    filters=(
        FilterField(
            "status", NegativeStockException.status, _CHOICE, choices=tuple(DecisionStatus)
        ),
        FilterField("product_id", NegativeStockException.product_id, _UUID),
        FilterField("location_id", NegativeStockException.location_id, _UUID),
        FilterField("warehouse_id", StorageLocation.warehouse_id, _UUID),
    ),
    sorts=(SortField("created_at", NegativeStockException.created_at, _DATETIME),),
    search_columns=(NegativeStockException.reason,),
)
COUNT_SPEC: Final = QuerySpec(
    tiebreaker=InventoryCount.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", InventoryCount.status, _CHOICE, choices=tuple(CountStatus)),
        FilterField("warehouse_id", InventoryCount.warehouse_id, _UUID),
    ),
    sorts=(
        SortField("created_at", InventoryCount.created_at, _DATETIME),
        SortField("number", InventoryCount.number, _STRING),
    ),
    search_columns=(InventoryCount.number, InventoryCount.note),
)
# Joined with the bin and the product, for the order that people walk in.
COUNT_LINE_SPEC: Final = QuerySpec(
    tiebreaker=InventoryCountLine.id,
    default_sort=("location_code", "product_number"),
    filters=(
        FilterField("location_id", InventoryCountLine.location_id, _UUID),
        FilterField("product_id", InventoryCountLine.product_id, _UUID),
        FilterField("counted_at", InventoryCountLine.counted_at, _DATETIME, nullable=True),
    ),
    sorts=(
        SortField("location_code", StorageLocation.code, _STRING),
        SortField("product_number", Product.number, _STRING),
    ),
    search_columns=(Product.number, Product.name_en, Product.name_ar, Product.part_number),
    allow_total=True,
)
# Joined with the product.
REORDER_SPEC: Final = QuerySpec(
    tiebreaker=ReorderRule.id,
    default_sort=("product_number",),
    filters=(
        FilterField("product_id", ReorderRule.product_id, _UUID),
        FilterField("warehouse_id", ReorderRule.warehouse_id, _UUID),
    ),
    sorts=(SortField("product_number", Product.number, _STRING),),
    search_columns=(Product.number, Product.name_en, Product.name_ar, Product.part_number),
    allow_total=True,
)
