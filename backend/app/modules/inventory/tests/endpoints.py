"""Every endpoint of the module, with its access rule and a valid request for it (D-057)."""

import uuid
from dataclasses import asdict, dataclass, fields
from typing import Any, Final

from app.modules.inventory import permissions
from app.modules.inventory.tests.controlled import control_stock
from app.modules.inventory.tests.stocked import move_stock
from app.modules.inventory.tests.support import (
    ADJUSTMENTS,
    BY_BARCODE,
    CATEGORIES,
    COUNTS,
    EXCEPTIONS,
    ISSUES,
    LOCATIONS,
    LOTS,
    MANUFACTURERS,
    MOVES,
    OPERATIONS,
    PRODUCTS,
    RECEIPTS,
    REORDER_RULES,
    RESERVATIONS,
    RETURNS,
    SERIALS,
    STOCK,
    TRANSFERS,
    UNITS,
    WAREHOUSES,
    Stockroom,
)
from tests.support.api import MEMBER, Endpoint

BARCODE: Final = "SYN-0001"
PRODUCT_IMPORTS: Final = "/api/v1/product-imports"
# What the import endpoints are given: the test that expects them to succeed uploads it first.
IMPORT_FILE_ID: Final = uuid.uuid7()


@dataclass(frozen=True)
class InventoryRecords:
    product_id: uuid.UUID
    idle_product_id: uuid.UUID
    category_id: uuid.UUID
    idle_category_id: uuid.UUID
    manufacturer_id: uuid.UUID
    idle_manufacturer_id: uuid.UUID
    unit_id: uuid.UUID
    idle_unit_id: uuid.UUID
    warehouse_id: uuid.UUID
    idle_warehouse_id: uuid.UUID
    location_id: uuid.UUID
    idle_location_id: uuid.UUID
    branch_id: uuid.UUID
    # A warehouse where a product, and an item with a serial number, went through.
    busy_warehouse_id: uuid.UUID
    bin_id: uuid.UUID
    other_bin_id: uuid.UUID
    stocked_product_id: uuid.UUID
    operation_id: uuid.UUID
    issued_move_id: uuid.UUID
    serial_id: uuid.UUID
    reservation_id: uuid.UUID
    adjustment_id: uuid.UUID
    exception_id: uuid.UUID
    approved_exception_id: uuid.UUID
    count_id: uuid.UUID
    counted_bin_id: uuid.UUID
    rule_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> InventoryRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return InventoryRecords(*[uuid.uuid7() for _ in fields(InventoryRecords)])


async def inventory_records(stockroom: Stockroom) -> InventoryRecords:
    """None of the lists' entries is in use, so each can be deleted."""
    warehouse_id = await stockroom.warehouse()
    moved = await move_stock(stockroom)
    controlled = await control_stock(stockroom, moved)
    return InventoryRecords(
        product_id=await stockroom.product(barcode=BARCODE),
        idle_product_id=await stockroom.product(status="inactive"),
        category_id=await stockroom.category(),
        idle_category_id=await stockroom.category(status="inactive"),
        manufacturer_id=await stockroom.manufacturer(),
        idle_manufacturer_id=await stockroom.manufacturer(status="inactive"),
        unit_id=await stockroom.unit(),
        idle_unit_id=await stockroom.unit(status="inactive"),
        warehouse_id=warehouse_id,
        idle_warehouse_id=await stockroom.warehouse(status="inactive"),
        location_id=await stockroom.location(warehouse_id),
        idle_location_id=await stockroom.location(warehouse_id, status="inactive"),
        branch_id=stockroom.staff.records.branch_id,
        busy_warehouse_id=moved.warehouse_id,
        bin_id=moved.bin_id,
        other_bin_id=moved.other_bin_id,
        stocked_product_id=moved.product_id,
        operation_id=moved.issue_id,
        issued_move_id=moved.issued_move_id,
        serial_id=moved.serial_id,
        **asdict(controlled),
    )


type InventoryEndpoint = Endpoint[InventoryRecords]


def _version(_: InventoryRecords) -> dict[str, Any]:
    return {"version": 1}


def _import_file(_: InventoryRecords) -> dict[str, Any]:
    return {"file_id": str(IMPORT_FILE_ID)}


def _entry(_: InventoryRecords) -> dict[str, Any]:
    return {"code": f"SYN-{uuid.uuid7().hex[-10:]}", "name_en": "Synthetic"}


def _product(records: InventoryRecords) -> dict[str, Any]:
    return {
        "kind": "equipment",
        "name_en": "Synthetic",
        "category_id": str(records.category_id),
        "unit_id": str(records.unit_id),
    }


def _renamed(_: InventoryRecords) -> dict[str, Any]:
    return {"version": 1, "name_en": "Synthetic, renamed"}


def _warehouse(records: InventoryRecords) -> dict[str, Any]:
    return _entry(records) | {"branch_id": str(records.branch_id)}


def _location(records: InventoryRecords) -> dict[str, Any]:
    return _entry(records) | {"warehouse_id": str(records.warehouse_id)}


def _operation(records: InventoryRecords, **line: Any) -> dict[str, Any]:
    line = {"quantity": "1", **{name: str(value) for name, value in line.items()}}
    return {"warehouse_id": str(records.busy_warehouse_id), "lines": [line]}


def _stocked(records: InventoryRecords) -> dict[str, Any]:
    """For a receipt, without a cost, and for an issue."""
    return _operation(records, product_id=records.stocked_product_id, location_id=records.bin_id)


def _transfer(records: InventoryRecords) -> dict[str, Any]:
    body = _operation(
        records,
        product_id=records.stocked_product_id,
        from_location_id=records.bin_id,
        to_location_id=records.other_bin_id,
    )
    return body | {"to_warehouse_id": str(records.busy_warehouse_id)}


def _return(records: InventoryRecords) -> dict[str, Any]:
    return _operation(records, move_id=records.issued_move_id, location_id=records.bin_id)


def _place(records: InventoryRecords, **values: Any) -> dict[str, Any]:
    product, place = str(records.stocked_product_id), str(records.bin_id)
    return {"product_id": product, "location_id": place, "quantity": "1"} | values


def _reservation(records: InventoryRecords) -> dict[str, Any]:
    return _place(records, note="Synthetic")


def _adjustment(records: InventoryRecords) -> dict[str, Any]:
    lines = [_place(records, quantity="-1")]
    return {"warehouse_id": str(records.busy_warehouse_id), "reason": "loss", "lines": lines}


def _exception(records: InventoryRecords) -> dict[str, Any]:
    return _place(records, location_id=str(records.location_id), reason="Synthetic")


def _count(records: InventoryRecords) -> dict[str, Any]:
    return {"warehouse_id": str(records.warehouse_id)}


def _counted(records: InventoryRecords) -> dict[str, Any]:
    line = _place(records, location_id=str(records.counted_bin_id), counted_quantity="2")
    del line["quantity"]
    return {"lines": [line]}


def _rule(records: InventoryRecords) -> dict[str, Any]:
    product, warehouse = str(records.stocked_product_id), str(records.warehouse_id)
    points = {"minimum_quantity": "1", "reorder_point": "2"}
    return {"product_id": product, "warehouse_id": warehouse} | points


def _point(_: InventoryRecords) -> dict[str, Any]:
    return {"version": 1, "reorder_point": "50"}


def _again(_: InventoryRecords) -> dict[str, Any]:
    return {"version": 2}


def _rejection(_: InventoryRecords) -> dict[str, Any]:
    return {"version": 1, "note": "Synthetic"}


def _of(
    path: str,
    resource: str,
    new: Any,
    manage: str = permissions.PRODUCTS_MANAGE,
    view: str = permissions.VIEW,
) -> tuple[InventoryEndpoint, ...]:
    """What every kind of record has."""
    item = f"{path}/{{id}}"
    return (
        Endpoint("GET", path, view, resource),
        Endpoint("POST", path, manage, resource, new),
        Endpoint("GET", item, view, resource),
        Endpoint("PATCH", item, manage, resource, _renamed),
        Endpoint("DELETE", item, manage, resource),
        Endpoint("POST", f"{item}/actions/activate", manage, f"idle_{resource}", _version),
        Endpoint("POST", f"{item}/actions/deactivate", manage, resource, _version),
    )


def _records(
    path: str, resource: str, new: Any, permission: str, keyed: bool
) -> tuple[InventoryEndpoint, ...]:
    """What everything that is asked for, or planned, has."""
    return (
        Endpoint("GET", path, permissions.VIEW, resource),
        Endpoint("POST", path, permission, resource, new, keyed=keyed),
        Endpoint("GET", f"{path}/{{id}}", permissions.VIEW, resource),
    )


def _action(
    path: str,
    name: str,
    permission: str,
    resource: str,
    body: Any = _version,
    *,
    keyed: bool = False,
) -> InventoryEndpoint:
    url = f"{path}/{{id}}/actions/{name}"
    return Endpoint("POST", url, permission, resource, body, keyed=keyed)


# Whoever asked withdraws it, and nobody else, whatever they may do.
OWN_ONLY: Final = {f"{path}/{{id}}/actions/cancel" for path in (ADJUSTMENTS, EXCEPTIONS)}
ENDPOINTS: Final[tuple[InventoryEndpoint, ...]] = (
    *_of(PRODUCTS, "product", _product),
    Endpoint("GET", BY_BARCODE, permissions.VIEW, "product", query=f"code={BARCODE}"),
    Endpoint(
        "POST",
        f"{PRODUCT_IMPORTS}/actions/check",
        permissions.PRODUCTS_MANAGE,
        "product",
        _import_file,
    ),
    Endpoint("POST", PRODUCT_IMPORTS, permissions.PRODUCTS_MANAGE, "product", _import_file),
    *_of(CATEGORIES, "category", _entry),
    *_of(MANUFACTURERS, "manufacturer", _entry),
    *_of(UNITS, "unit", _entry, view=MEMBER),
    *_of(WAREHOUSES, "warehouse", _warehouse, permissions.WAREHOUSES_MANAGE),
    *_of(LOCATIONS, "location", _location, permissions.WAREHOUSES_MANAGE),
    Endpoint("POST", RECEIPTS, permissions.MOVES_CREATE, "operation", _stocked, keyed=True),
    Endpoint("POST", ISSUES, permissions.MOVES_CREATE, "operation", _stocked, keyed=True),
    Endpoint("POST", TRANSFERS, permissions.MOVES_CREATE, "operation", _transfer, keyed=True),
    Endpoint("POST", RETURNS, permissions.MOVES_CREATE, "operation", _return, keyed=True),
    Endpoint("GET", OPERATIONS, permissions.VIEW, "operation"),
    Endpoint("GET", f"{OPERATIONS}/{{id}}", permissions.VIEW, "operation"),
    Endpoint("GET", STOCK, permissions.VIEW, "stocked_product"),
    Endpoint("GET", f"{PRODUCTS}/{{id}}/stock", permissions.VIEW, "stocked_product"),
    Endpoint("GET", MOVES, permissions.VIEW, "operation"),
    Endpoint("GET", LOTS, permissions.VIEW, "serial"),
    Endpoint("GET", SERIALS, permissions.VIEW, "serial"),
    Endpoint("GET", f"{SERIALS}/{{id}}", permissions.VIEW, "serial"),
    *_records(RESERVATIONS, "reservation", _reservation, permissions.RESERVATIONS_MANAGE, True),
    _action(RESERVATIONS, "release", permissions.RESERVATIONS_MANAGE, "reservation"),
    *_records(ADJUSTMENTS, "adjustment", _adjustment, permissions.MOVES_CREATE, True),
    _action(ADJUSTMENTS, "approve", permissions.ADJUSTMENTS_APPROVE, "adjustment", keyed=True),
    _action(ADJUSTMENTS, "reject", permissions.ADJUSTMENTS_APPROVE, "adjustment", _rejection),
    _action(ADJUSTMENTS, "cancel", permissions.MOVES_CREATE, "adjustment"),
    *_records(EXCEPTIONS, "exception", _exception, permissions.MOVES_CREATE, False),
    _action(EXCEPTIONS, "approve", permissions.NEGATIVE_STOCK_APPROVE, "exception"),
    _action(EXCEPTIONS, "reject", permissions.NEGATIVE_STOCK_APPROVE, "exception", _rejection),
    _action(EXCEPTIONS, "cancel", permissions.MOVES_CREATE, "exception"),
    _action(EXCEPTIONS, "close", permissions.NEGATIVE_STOCK_APPROVE, "approved_exception", _again),
    *_records(COUNTS, "count", _count, permissions.COUNTS_MANAGE, False),
    Endpoint("GET", f"{COUNTS}/{{id}}/lines", permissions.VIEW, "count"),
    Endpoint("PUT", f"{COUNTS}/{{id}}/lines", permissions.COUNTS_MANAGE, "count", _counted),
    _action(COUNTS, "complete", permissions.COUNTS_MANAGE, "count"),
    _action(COUNTS, "cancel", permissions.COUNTS_MANAGE, "count"),
    *_records(REORDER_RULES, "rule", _rule, permissions.WAREHOUSES_MANAGE, False),
    Endpoint("GET", f"{REORDER_RULES}/due", permissions.VIEW, "rule"),
    Endpoint("PATCH", f"{REORDER_RULES}/{{id}}", permissions.WAREHOUSES_MANAGE, "rule", _point),
    Endpoint("DELETE", f"{REORDER_RULES}/{{id}}", permissions.WAREHOUSES_MANAGE, "rule"),
)
