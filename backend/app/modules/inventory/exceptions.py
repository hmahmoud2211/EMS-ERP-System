"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class InventoryError(StrEnum):
    # A category can't be under itself, or under one that is under it.
    HIERARCHY_CYCLE = "inventory.hierarchy_cycle"
    # A category in use is under one in use.
    PARENT_INACTIVE = "inventory.parent_inactive"
    # Categories in use are still under this one.
    ACTIVE_DEPENDENTS = "inventory.active_dependents"
    # What has serial numbers is counted one by one.
    SERIAL_NEEDS_WHOLE_UNIT = "inventory.serial_needs_whole_unit"


def inventory_error(code: InventoryError) -> AppError:
    return AppError(code, status_code=409)
