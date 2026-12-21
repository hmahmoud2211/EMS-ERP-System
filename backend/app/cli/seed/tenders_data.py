"""The synthetic tenders: one being prepared with its site visit, one whose quotation is still with
its approver, and one handed in that waits for the issuer's decision.

Every value and reference is made up for the demo.
"""

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final

from app.cli.seed.crm_data import ENGINEER, MANAGER
from app.modules.tenders.enums import DeadlineKind, TenderKind

# A day ahead, for a deadline that is reminded of.
DAY: Final = 24 * 60


class Step(StrEnum):
    """How far the seed takes a tender."""

    OPEN = "open"
    SUBMITTED = "submitted"


@dataclass(frozen=True)
class Date:
    """A deadline other than the submission, `in_days` from the day the seed runs."""

    kind: DeadlineKind
    in_days: int
    remind_minutes_before: int | None = DAY


@dataclass(frozen=True)
class Bid:
    """`deal` is the title of the opportunity it is part of, whose customer issued it. `offer` is
    the title of the quotation that is its commercial offer, if it has one yet."""

    title: str
    kind: TenderKind
    deal: str
    owner: str
    currency: str
    estimated_value: str
    reference: str
    due_in_days: int
    needs_technical_offer: bool
    step: Step
    offer: str | None = None
    dates: tuple[Date, ...] = field(default=())


BIDS: Final = (
    Bid(
        "Synthetic leak detection for the network, public tender",
        TenderKind.PUBLIC_TENDER,
        "Synthetic leak detection pilot",
        ENGINEER,
        "EGP",
        "650000",
        "SYN-PT-2027-014",
        21,
        True,
        Step.OPEN,
        dates=(Date(DeadlineKind.SITE_VISIT, 7), Date(DeadlineKind.CLARIFICATIONS, 12)),
    ),
    Bid(
        "Synthetic SCADA upgrade, request for quotation",
        TenderKind.RFQ,
        "Synthetic SCADA upgrade for pumping stations",
        MANAGER,
        "EGP",
        "2400000",
        "SYN-RFQ-0387",
        10,
        False,
        Step.OPEN,
        offer="Synthetic SCADA upgrade, phase one",
    ),
    Bid(
        "Synthetic power monitoring, request for proposal",
        TenderKind.RFP,
        "Synthetic power monitoring",
        MANAGER,
        "USD",
        "95000",
        "SYN-RFP-DC-22",
        14,
        False,
        Step.SUBMITTED,
        offer="Synthetic power monitoring for the data hall",
        dates=(Date(DeadlineKind.BID_OPENING, 16, None),),
    ),
)
