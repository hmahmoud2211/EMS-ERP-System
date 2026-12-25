"""The synthetic purchases (P6-13): one from its request to its suppliers' invoices, one waiting for
its approval, and an order that waits too. Suppliers are made up, prices are round numbers for the
demo, and no invoice has a tax: which one applies is the organization's to say."""

from dataclasses import dataclass
from typing import Final

from app.cli.seed.stock_data import CABLE, FAN

PLC: Final = "Synthetic compact PLC"
# Who does what: whoever asks, orders, and receives never decides on it (SoD-05).
ENGINEER: Final = "engineering.manager"
LEAD: Final = "automation.lead"
MANAGER: Final = "procurement.manager"
OFFICER: Final = "purchasing.officer"


@dataclass(frozen=True)
class Maker:
    """A supplier, and whom to write to there."""

    name_en: str
    name_ar: str
    contact: str
    email: str
    # Whether the procurement manager put it on the approved list.
    approved: bool = True


NILE: Final = Maker(
    "Synthetic Nile Controls",
    "النيل للتحكم التجريبية",
    "Synthetic Nile Sales Desk",
    "sales@nile-controls.example",
)
DELTA: Final = Maker(
    "Synthetic Delta Automation",
    "الدلتا للأتمتة التجريبية",
    "Synthetic Delta Sales Desk",
    "sales@delta-automation.example",
)
CANAL: Final = Maker(
    "Synthetic Canal Electrical Supplies",
    "القناة للتوريدات الكهربائية التجريبية",
    "Synthetic Canal Counter",
    "counter@canal-electrical.example",
    approved=False,
)
SUPPLIERS: Final = (NILE, DELTA, CANAL)


@dataclass(frozen=True)
class Needed:
    """A product, or, described, something that the catalogue doesn't have."""

    quantity: str
    product: str | None = None
    description: str | None = None
    unit: str | None = None


@dataclass(frozen=True)
class Request:
    title: str
    reason: str
    department: str
    asked_by: str
    lines: tuple[Needed, ...]
    approved: bool = True


PANEL: Final = Request(
    "Synthetic spares for the pump panels",
    "Synthetic: the panels of the client's plant have no spares.",
    "SYN-ENG",
    ENGINEER,
    (Needed("10", FAN), Needed("2", PLC)),
)
WORKSHOP: Final = Request(
    "Synthetic workshop benches",
    "Synthetic: the panel workshop has one bench too few.",
    "SYN-AUT",
    LEAD,
    (Needed("2", description="Synthetic steel workbench", unit="PCS"),),
)
SITE_CABLE: Final = Request(
    "Synthetic cable for the next site",
    "Synthetic: what is left goes to the Alexandria branch.",
    "SYN-AUT",
    LEAD,
    (Needed("300", CABLE),),
    approved=False,
)
REQUESTS: Final = (PANEL, WORKSHOP, SITE_CABLE)

RFQ_TITLE: Final = "Synthetic quotations for the panel spares"
WHY_NILE: Final = "Synthetic: the lower of the two, and it delivers a week sooner."


@dataclass(frozen=True)
class Quoted:
    supplier: Maker
    reference: str
    # For one of each line of `PANEL`, in its order.
    prices: tuple[str, ...]
    delivery: str
    lead_time_days: int


QUOTED: Final = (
    Quoted(NILE, "SYN-Q-NILE-1", ("820", "9400"), "500", 14),
    Quoted(DELTA, "SYN-Q-DELTA-1", ("870", "9650"), "350", 21),
)

PANEL_ORDER: Final = "Synthetic order of the panel spares"
# Made without a quotation, so it says so to whoever approves it.
BENCH_ORDER: Final = "Synthetic order of the workbenches"
BENCH_PRICE: Final = "3200"

# The fans came, one of them broken, and one PLC of the two: the order still expects the rest.
DELIVERY_NOTE: Final = "SYN-DN-001"
DELIVERED: Final = "Synthetic first delivery"
BROKEN_FAN: Final = "Synthetic: its blade is cracked."
CAME_FANS: Final = 10
CAME_PLC: Final = "SYN-PLC-101"

# What the first bills is what was kept, at the order's prices. The second bills both PLCs, though
# one came, and at a higher price: it waits for the finance manager.
MATCHED: Final = "SYN-INV-NILE-1"
EXCEPTION: Final = "SYN-INV-NILE-2"
WRONG_PRICE: Final = "9900"
