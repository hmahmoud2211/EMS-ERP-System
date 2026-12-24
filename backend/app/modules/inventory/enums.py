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
