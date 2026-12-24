"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class InventoryError(StrEnum):
    # A category can't be under itself, or under one that is under it.
    HIERARCHY_CYCLE = "inventory.hierarchy_cycle"
    # A category in use is under one in use.
    PARENT_INACTIVE = "inventory.parent_inactive"
    # Categories in use are still under this one.
    ACTIVE_DEPENDENTS = "inventory.active_dependents"
    # What has serial numbers is counted one by one.
    SERIAL_NEEDS_WHOLE_UNIT = "inventory.serial_needs_whole_unit"
    # The ledger counts a product in its unit and by its tracking, so neither changes any more.
    PRODUCT_HAS_MOVED = "inventory.product_has_moved"
    # A warehouse is used while its branch is.
    BRANCH_INACTIVE = "inventory.branch_inactive"
    # There is still something in the warehouse or the bin.
    HOLDS_STOCK = "inventory.holds_stock"
    # A serial number is received once. After an issue, it comes back by a return.
    SERIAL_KNOWN = "inventory.serial_known"
    # The lot is known with another expiry date.
    LOT_EXPIRY_DIFFERS = "inventory.lot_expiry_differs"
    # The first receipt of a product says what it cost: a cost is never guessed.
    COST_UNKNOWN = "inventory.cost_unknown"
    # More would come back than the issue took.
    RETURN_EXCEEDS_ISSUE = "inventory.return_exceeds_issue"


def inventory_error(code: InventoryError, *details: ErrorDetail) -> AppError:
    return AppError(code, status_code=409, details=list(details))
