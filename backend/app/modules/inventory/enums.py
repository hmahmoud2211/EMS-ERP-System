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
    # An adjustment took it out for good: lost, or too damaged to use.
    SCRAPPED = "scrapped"


class MoveKind(StrEnum):
    # Into stock, from outside.
    RECEIPT = "receipt"
    # Out of stock, to be used.
    ISSUE = "issue"
    # From one bin to another, also in another warehouse.
    TRANSFER = "transfer"
    # Back into stock, of what an issue took.
    RETURN = "return"
    # In or out, because the stock wasn't what the ledger said. Somebody else approved it.
    ADJUSTMENT = "adjustment"


class ReservationStatus(StrEnum):
    ACTIVE = "active"
    # All of it was issued.
    CONSUMED = "consumed"
    # What was left of it is free again.
    RELEASED = "released"


class AdjustmentReason(StrEnum):
    # What a count found. Only a count gives it.
    COUNT = "count"
    DAMAGE = "damage"
    LOSS = "loss"
    FOUND = "found"
    CORRECTION = "correction"


class StockRequestStatus(StrEnum):
    """Of what somebody else has to approve."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    # By whoever asked.
    CANCELLED = "cancelled"
    # Of an exception that was approved: it holds no more.
    CLOSED = "closed"


class CountStatus(StrEnum):
    OPEN = "open"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
