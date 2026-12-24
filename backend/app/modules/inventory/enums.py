"""Enumerations of the inventory module."""

from enum import StrEnum


class ProductKind(StrEnum):
    EQUIPMENT = "equipment"
    SPARE_PART = "spare_part"
    CONSUMABLE = "consumable"
    # Bought and quoted, and never in stock.
    SERVICE = "service"


class Tracking(StrEnum):
    """How each item in stock is told from the others."""

    NONE = "none"
    # By the batch it was made in.
    LOT = "lot"
    # One by one: from procurement to installation, warranty, and replacement.
    SERIAL = "serial"


class SerialStatus(StrEnum):
    """Where one numbered item is. Installation, warranty, and repair come with maintenance."""

    IN_STOCK = "in_stock"
    ISSUED = "issued"


class MoveKind(StrEnum):
    # Into stock, from outside.
    RECEIPT = "receipt"
    # Out of stock, to be used.
    ISSUE = "issue"
    # From one bin to another, also in another warehouse.
    TRANSFER = "transfer"
    # Back into stock, of what an issue took.
    RETURN = "return"
