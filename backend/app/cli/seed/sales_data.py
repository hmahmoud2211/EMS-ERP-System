"""The synthetic quotations: one in draft, one with its approver, and one the customer accepted.

Every amount is made up for the demo. No tax rate is proposed (Q-004): the quotations have none.
"""

from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from app.cli.seed.crm_data import ENGINEER, MANAGER


class Stage(StrEnum):
    """How far the seed takes a quotation."""

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    ACCEPTED = "accepted"


@dataclass(frozen=True)
class Item:
    kind: str
    description: str
    unit: str
    quantity: str
    unit_price: str
    unit_cost: str


@dataclass(frozen=True)
class Part:
    title: str
    items: tuple[Item, ...]


@dataclass(frozen=True)
class Offer:
    """`deal` is the title of the opportunity it answers, whose customer it is for."""

    title: str
    deal: str
    owner: str
    currency: str
    stage: Stage
    parts: tuple[Part, ...]
    payment_terms: str
    delivery_terms: str


_PANELS: Final = Part(
    "Synthetic control panels",
    (
        Item("equipment", "Synthetic PLC panel", "set", "4", "180000", "132000"),
        Item("equipment", "Synthetic remote I/O cabinet", "set", "6", "42000", "30500"),
        Item("installation", "Synthetic panel installation", "lot", "1", "95000", "61000"),
    ),
)
_SOFTWARE: Final = Part(
    "Synthetic engineering and software",
    (
        Item("engineering", "Synthetic SCADA engineering", "day", "40", "6500", "3900"),
        Item("labor", "Synthetic commissioning team", "day", "15", "5200", "3100"),
    ),
)
_METERS: Final = Part(
    "Synthetic metering",
    (
        Item("equipment", "Synthetic power quality meter", "each", "24", "1450", "1020"),
        Item("subcontractor", "Synthetic cabling subcontract", "lot", "1", "9800", "7600"),
        Item("shipping_customs", "Synthetic shipping and customs", "lot", "1", "3200", "2900"),
    ),
)
_LINE: Final = Part(
    "Synthetic packaging line",
    (
        Item("equipment", "Synthetic servo drive set", "set", "8", "64000", "47000"),
        Item("engineering", "Synthetic motion programming", "day", "25", "6000", "3600"),
    ),
)

OFFERS: Final = (
    Offer(
        "Synthetic packaging line automation, first offer",
        "Synthetic packaging line automation",
        ENGINEER,
        "EGP",
        Stage.DRAFT,
        (_LINE,),
        "Synthetic terms: 30% advance, 60% on delivery, 10% on handover.",
        "Synthetic terms: twelve weeks from the advance payment.",
    ),
    Offer(
        "Synthetic SCADA upgrade, phase one",
        "Synthetic SCADA upgrade for pumping stations",
        MANAGER,
        "EGP",
        Stage.IN_REVIEW,
        (_PANELS, _SOFTWARE),
        "Synthetic terms: 20% advance, then monthly progress payments.",
        "Synthetic terms: sixteen weeks from the purchase order.",
    ),
    Offer(
        "Synthetic power monitoring for the data hall",
        "Synthetic power monitoring",
        MANAGER,
        "USD",
        Stage.ACCEPTED,
        (_METERS,),
        "Synthetic terms: 40% advance, 60% on commissioning.",
        "Synthetic terms: eight weeks from the advance payment.",
    ),
)
