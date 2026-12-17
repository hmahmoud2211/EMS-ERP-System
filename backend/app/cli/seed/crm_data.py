"""Synthetic customers, leads, and opportunities (D-124). Every value is a round number that nobody
offered or paid, and every name says "Synthetic"."""

from dataclasses import dataclass
from typing import Final

from app.modules.crm.enums import ActivityKind

MANAGER: Final = "sales.manager"
ENGINEER: Final = "sales.engineer"

# (English name, Arabic name)
SEGMENTS: Final = (
    ("Synthetic water utilities", "مرافق مياه تجريبية"),
    ("Synthetic industry", "صناعة تجريبية"),
    ("Synthetic buildings", "مبان تجريبية"),
)


@dataclass(frozen=True)
class Buyer:
    """A customer, and the person there whom the sales team talks to."""

    name_en: str
    name_ar: str
    segment: str
    city: str
    owner: str
    contact: str
    job_title: str


CUSTOMERS: Final = (
    Buyer(
        "Synthetic Water Utility",
        "مرفق المياه التجريبي",
        SEGMENTS[0][0],
        "Alexandria",
        MANAGER,
        "Synthetic Plant Director",
        "Plant director",
    ),
    Buyer(
        "Synthetic Food Factory",
        "مصنع الأغذية التجريبي",
        SEGMENTS[1][0],
        "Giza",
        ENGINEER,
        "Synthetic Maintenance Head",
        "Head of maintenance",
    ),
    Buyer(
        "Synthetic Data Center",
        "مركز البيانات التجريبي",
        SEGMENTS[2][0],
        "Cairo",
        MANAGER,
        "Synthetic Facility Manager",
        "Facility manager",
    ),
    Buyer(
        "Synthetic Property Developer",
        "المطور العقاري التجريبي",
        SEGMENTS[2][0],
        "Cairo",
        ENGINEER,
        "Synthetic Projects Director",
        "Projects director",
    ),
)


@dataclass(frozen=True)
class Deal:
    """`step` counts the open stages from the first, as the organization orders them."""

    title: str
    customer: str
    owner: str
    step: int
    value: str
    currency: str
    closes_in_days: int
    won: bool | None = None


DEALS: Final = (
    Deal(
        "Synthetic SCADA upgrade for pumping stations",
        "Synthetic Water Utility",
        MANAGER,
        5,
        "2400000",
        "EGP",
        30,
    ),
    Deal(
        "Synthetic leak detection pilot",
        "Synthetic Water Utility",
        ENGINEER,
        2,
        "650000",
        "EGP",
        75,
    ),
    Deal(
        "Synthetic packaging line automation",
        "Synthetic Food Factory",
        ENGINEER,
        4,
        "1800000",
        "EGP",
        45,
    ),
    Deal(
        "Synthetic energy metering",
        "Synthetic Food Factory",
        ENGINEER,
        5,
        "420000",
        "EGP",
        0,
        True,
    ),
    Deal(
        "Synthetic power monitoring",
        "Synthetic Data Center",
        MANAGER,
        6,
        "95000",
        "USD",
        14,
    ),
    Deal(
        "Synthetic building management system",
        "Synthetic Property Developer",
        ENGINEER,
        1,
        "3100000",
        "EGP",
        120,
    ),
    Deal(
        "Synthetic parking control",
        "Synthetic Property Developer",
        ENGINEER,
        3,
        "300000",
        "EGP",
        0,
        False,
    ),
)


@dataclass(frozen=True)
class Enquiry:
    """A lead: nobody's customer yet."""

    subject: str
    owner: str
    contact: str
    company: str | None = None
    contacted: bool = False


ENQUIRIES: Final = (
    Enquiry(
        "Synthetic tank level monitoring",
        ENGINEER,
        "Synthetic Utilities Engineer",
        "Synthetic Chemicals Plant",
    ),
    Enquiry(
        "Synthetic chiller plant controls",
        ENGINEER,
        "Synthetic Hospital Engineer",
        "Synthetic Hospital",
        contacted=True,
    ),
    Enquiry("Synthetic irrigation control", MANAGER, "Synthetic Farm Owner"),
)


@dataclass(frozen=True)
class Plan:
    """A call, meeting, or visit, so many days from the day of the run. With a result, it took
    place."""

    subject: str
    about: str  # A deal's title, or an enquiry's subject.
    owner: str
    kind: ActivityKind
    in_days: int
    result: str | None = None


PLANS: Final = (
    Plan(
        "Synthetic site survey",
        DEALS[0].title,
        MANAGER,
        ActivityKind.VISIT,
        -6,
        "Synthetic result: the stations were surveyed.",
    ),
    Plan(
        "Synthetic follow-up on the quotation",
        DEALS[0].title,
        MANAGER,
        ActivityKind.FOLLOW_UP,
        2,
    ),
    Plan(
        "Synthetic technical meeting",
        DEALS[2].title,
        ENGINEER,
        ActivityKind.MEETING,
        3,
    ),
    # Late on purpose, so that the app has one to show as overdue.
    Plan(
        "Synthetic call about the pilot",
        DEALS[1].title,
        ENGINEER,
        ActivityKind.CALL,
        -1,
    ),
    Plan(
        "Synthetic introduction call",
        ENQUIRIES[1].subject,
        ENGINEER,
        ActivityKind.CALL,
        1,
    ),
)
