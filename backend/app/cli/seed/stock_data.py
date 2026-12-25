"""The synthetic stock (P6-05): two warehouses, and what came into them, went out, and moved between
them. Costs are round numbers made up for the demo, in the organization's currency."""

from dataclasses import dataclass
from datetime import date
from typing import Final

# (code, English name, Arabic name, branch)
WAREHOUSES: Final = (
    ("SYN-WH1", "Synthetic Main Store", "المخزن الرئيسي التجريبي", "SYN-HQ"),
    ("SYN-WH2", "Synthetic Alexandria Store", "مخزن الإسكندرية التجريبي", "SYN-ALX"),
)
MAIN_STORE: Final = WAREHOUSES[0][0]
BRANCH_STORE: Final = WAREHOUSES[1][0]

# Beside the bin that every warehouse starts with, `MAIN`.
# (warehouse, code, English name, Arabic name, whether for damaged stock)
BINS: Final = (
    (MAIN_STORE, "SYN-A1", "Synthetic shelf A1", "رف تجريبي أ1", False),
    (MAIN_STORE, "SYN-A2", "Synthetic shelf A2", "رف تجريبي أ2", False),
    (MAIN_STORE, "SYN-DMG", "Synthetic damaged goods", "بضائع تالفة تجريبية", True),
)

TRANSMITTER: Final = "Synthetic pressure transmitter"
FAN: Final = "Synthetic drive cooling fan"
CABLE: Final = "Synthetic signal cable"
CLEANER: Final = "Synthetic contact cleaner"


@dataclass(frozen=True)
class Stock:
    """Some of a product, in one bin."""

    product: str
    quantity: int
    bin: str
    unit_cost: str | None = None
    lot: str | None = None
    expires_on: date | None = None
    serials: tuple[str, ...] = ()


# An operation has no name, so its note tells whether it is there already.
OPENING: Final = "Synthetic opening stock"
SITE_VISIT: Final = "Synthetic parts for a site visit"
TO_BRANCH: Final = "Synthetic stock for the Alexandria branch"
KEPT: Final = "Synthetic: kept for the spare panel"
DAMAGED: Final = "Synthetic: one fan arrived broken"
COUNT: Final = "Synthetic yearly count"

CAME_IN: Final = (
    Stock("Synthetic compact PLC", 2, "SYN-A1", "9500", serials=("SYN-PLC-001", "SYN-PLC-002")),
    Stock(TRANSMITTER, 3, "SYN-A1", "4200", serials=("SYN-PT-001", "SYN-PT-002", "SYN-PT-003")),
    Stock("Synthetic electromagnetic flow meter", 1, "SYN-A1", "18000", serials=("SYN-FM-001",)),
    Stock(FAN, 12, "SYN-A2", "850"),
    Stock(CABLE, 500, "MAIN", "18.5"),
    Stock(CLEANER, 24, "SYN-A2", "95", lot="SYN-LOT-01", expires_on=date(2028, 6, 30)),
)
WENT_OUT: Final = (
    Stock(TRANSMITTER, 1, "SYN-A1", serials=("SYN-PT-003",)),
    Stock(FAN, 2, "SYN-A2"),
)
WENT_TO_BRANCH: Final = (Stock(CABLE, 120, "MAIN"), Stock(FAN, 3, "SYN-A2"))
RESERVED: Final = Stock(FAN, 2, "SYN-A2")
BROKEN: Final = Stock(FAN, -1, "SYN-A2")

# When to order again in the main store: (product, minimum, reorder point, how much). There is
# plenty of the cable; the others have run low, one below its minimum.
REORDERED: Final = (
    (CABLE, 100, 150, 300),
    (CLEANER, 10, 30, 24),
    (TRANSMITTER, 3, 4, 5),
)
