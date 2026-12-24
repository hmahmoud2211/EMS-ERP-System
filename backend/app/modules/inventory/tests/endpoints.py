"""Every endpoint of the module, with its access rule and a valid request for it (D-057)."""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from app.modules.inventory import permissions
from app.modules.inventory.tests.support import (
    BY_BARCODE,
    CATEGORIES,
    MANUFACTURERS,
    PRODUCTS,
    UNITS,
    Stockroom,
)
from tests.support.api import Endpoint

BARCODE: Final = "SYN-0001"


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

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> InventoryRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return InventoryRecords(*[uuid.uuid7() for _ in fields(InventoryRecords)])


async def inventory_records(stockroom: Stockroom) -> InventoryRecords:
    """None of the lists' entries is in use, so each can be deleted."""
    return InventoryRecords(
        product_id=await stockroom.product(barcode=BARCODE),
        idle_product_id=await stockroom.product(status="inactive"),
        category_id=await stockroom.category(),
        idle_category_id=await stockroom.category(status="inactive"),
        manufacturer_id=await stockroom.manufacturer(),
        idle_manufacturer_id=await stockroom.manufacturer(status="inactive"),
        unit_id=await stockroom.unit(),
        idle_unit_id=await stockroom.unit(status="inactive"),
    )


type InventoryEndpoint = Endpoint[InventoryRecords]


def _version(_: InventoryRecords) -> dict[str, Any]:
    return {"version": 1}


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


def _of(path: str, resource: str, new: Any) -> tuple[InventoryEndpoint, ...]:
    """What every kind of record has."""
    item, manage = f"{path}/{{id}}", permissions.PRODUCTS_MANAGE
    return (
        Endpoint("GET", path, permissions.VIEW, resource),
        Endpoint("POST", path, manage, resource, new),
        Endpoint("GET", item, permissions.VIEW, resource),
        Endpoint("PATCH", item, manage, resource, _renamed),
        Endpoint("DELETE", item, manage, resource),
        Endpoint("POST", f"{item}/actions/activate", manage, f"idle_{resource}", _version),
        Endpoint("POST", f"{item}/actions/deactivate", manage, resource, _version),
    )


ENDPOINTS: Final[tuple[InventoryEndpoint, ...]] = (
    *_of(PRODUCTS, "product", _product),
    Endpoint("GET", BY_BARCODE, permissions.VIEW, "product", query=f"code={BARCODE}"),
    *_of(CATEGORIES, "category", _entry),
    *_of(MANUFACTURERS, "manufacturer", _entry),
    *_of(UNITS, "unit", _entry),
)
