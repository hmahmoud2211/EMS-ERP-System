"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are a colleague's, so a scope decides whether the caller reaches them.
"""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.tenders import permissions
from app.modules.tenders.enums import TenderStatus
from app.modules.tenders.tests.support import DEADLINES, TENDERS, Tendering, soon
from tests.support.api import Endpoint

ITEM: Final = f"{TENDERS}/{{id}}"
ACTIONS: Final = f"{ITEM}/actions"
DEADLINE: Final = f"{TENDERS}/{{parent}}/deadlines/{{id}}"


@dataclass(frozen=True)
class TenderRecords:
    customer_id: uuid.UUID
    tender_id: uuid.UUID
    ready_id: uuid.UUID
    submitted_id: uuid.UUID
    deadline_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> TenderRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return TenderRecords(*[uuid.uuid7() for _ in fields(TenderRecords)])


async def tender_records(tendering: Tendering, owner: Person) -> TenderRecords:
    """An open tender with a site visit, one ready to hand in with an approved quotation, and one
    handed in, all the owner's."""
    tender_id = await tendering.tender(owner)
    customer_id = await tendering.office.customer(owner)
    quotation_id = await tendering.quoting.quotation(owner, "approved", customer_id=customer_id)
    return TenderRecords(
        customer_id=customer_id,
        tender_id=tender_id,
        ready_id=await tendering.tender(owner, customer_id=customer_id, quotation_id=quotation_id),
        submitted_id=await tendering.tender(owner, TenderStatus.SUBMITTED),
        deadline_id=await tendering.deadline(tender_id),
    )


type TenderEndpoint = Endpoint[TenderRecords]


def _version(_: TenderRecords) -> dict[str, Any]:
    return {"version": 1}


def _noted(_: TenderRecords) -> dict[str, Any]:
    return {"version": 1, "note": "Synthetic reason"}


def _opened(records: TenderRecords) -> dict[str, Any]:
    return {
        "kind": "public_tender",
        "customer_id": str(records.customer_id),
        "title": "Synthetic tender",
        "currency_code": "EGP",
        "submission_due_at": soon().isoformat(),
    }


ENDPOINTS: Final[tuple[TenderEndpoint, ...]] = (
    Endpoint("GET", TENDERS, permissions.VIEW, "tender"),
    Endpoint("POST", TENDERS, permissions.CREATE, "tender", _opened),
    Endpoint("GET", ITEM, permissions.VIEW, "tender"),
    Endpoint(
        "PATCH",
        ITEM,
        permissions.UPDATE,
        "tender",
        lambda _: {"version": 1, "title": "Synthetic renamed"},
    ),
    Endpoint("DELETE", ITEM, permissions.DELETE, "tender"),
    Endpoint("POST", f"{ACTIONS}/submit", permissions.SUBMIT, "ready", _version),
    Endpoint(
        "POST",
        f"{ACTIONS}/award",
        permissions.SUBMIT,
        "submitted",
        lambda _: {"version": 1, "awarded_value": "950.00"},
        keyed=True,
    ),
    Endpoint("POST", f"{ACTIONS}/lose", permissions.SUBMIT, "submitted", _version),
    Endpoint("POST", f"{ACTIONS}/decline", permissions.UPDATE, "tender", _noted),
    Endpoint("POST", f"{ACTIONS}/cancel", permissions.UPDATE, "tender", _version),
    Endpoint("GET", DEADLINES, permissions.VIEW, "deadline"),
    Endpoint(
        "POST",
        f"{ITEM}/deadlines",
        permissions.UPDATE,
        "tender",
        lambda _: {"kind": "bid_opening", "due_at": soon(20).isoformat()},
    ),
    Endpoint(
        "PATCH",
        DEADLINE,
        permissions.UPDATE,
        "deadline",
        lambda _: {"version": 1, "remind_minutes_before": 60},
        parent="tender",
    ),
    Endpoint("DELETE", DEADLINE, permissions.UPDATE, "deadline", parent="tender"),
)
