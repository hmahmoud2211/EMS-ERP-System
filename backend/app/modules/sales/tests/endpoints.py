"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are a colleague's, so a scope decides whether the caller reaches them.
"""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.sales import permissions
from app.modules.sales.models import QuotationLine, QuotationSection
from app.modules.sales.tests.support import QUOTATIONS, Quoting
from tests.support.api import MEMBER, Endpoint

ITEM: Final = f"{QUOTATIONS}/{{id}}"
OF_QUOTATION: Final = f"{QUOTATIONS}/{{parent}}"


@dataclass(frozen=True)
class SalesRecords:
    customer_id: uuid.UUID
    quotation_id: uuid.UUID
    section_id: uuid.UUID
    line_id: uuid.UUID
    approved_id: uuid.UUID
    sent_id: uuid.UUID
    rejected_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> SalesRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return SalesRecords(*[uuid.uuid7() for _ in fields(SalesRecords)])


async def sales_records(quoting: Quoting, owner: Person) -> SalesRecords:
    """A draft quotation with its bill of quantities, and others as far as each action needs,
    all the owner's. Their organization approves quotations."""
    await quoting.approved_by(await quoting.person())
    quotation_id = await quoting.quotation(owner)
    revision = await quoting.current(quotation_id)
    [section] = await quoting.office.all(
        QuotationSection, QuotationSection.revision_id == revision.id
    )
    [line] = await quoting.office.all(QuotationLine, QuotationLine.revision_id == revision.id)
    return SalesRecords(
        customer_id=await quoting.office.customer(owner),
        quotation_id=quotation_id,
        section_id=section.id,
        line_id=line.id,
        approved_id=await quoting.quotation(owner, "approved"),
        sent_id=await quoting.quotation(owner, "sent"),
        rejected_id=await quoting.quotation(owner, "rejected"),
    )


@dataclass(frozen=True)
class FirstRevision(Endpoint[SalesRecords]):
    """`/revisions/{revision_no}`: a number, not an id, of the quotation's first revision."""

    def url(self, records: SalesRecords | None = None) -> str:
        quotation_id = records.id_of(self.resource) if records else uuid.uuid7()
        return self.path.format(parent=quotation_id, id=1)


type SalesEndpoint = Endpoint[SalesRecords]


def _version(_: SalesRecords) -> dict[str, Any]:
    return {"version": 1}


def _opened(records: SalesRecords) -> dict[str, Any]:
    return {
        "customer_id": str(records.customer_id),
        "title": "Synthetic quotation",
        "currency_code": "EGP",
    }


def _line(records: SalesRecords) -> dict[str, Any]:
    return {
        "section_id": str(records.section_id),
        "kind": "labor",
        "description": "Synthetic commissioning",
        "unit": "day",
        "quantity": "2",
        "unit_price": "800",
    }


ACTIONS: Final = f"{ITEM}/actions"
ENDPOINTS: Final[tuple[SalesEndpoint, ...]] = (
    Endpoint("GET", QUOTATIONS, permissions.VIEW, "quotation"),
    Endpoint("GET", f"{QUOTATIONS}/summary", permissions.VIEW, "quotation"),
    Endpoint("POST", QUOTATIONS, permissions.CREATE, "quotation", _opened),
    Endpoint("GET", ITEM, MEMBER, "quotation"),
    Endpoint(
        "PATCH",
        ITEM,
        permissions.UPDATE,
        "quotation",
        lambda _: {"version": 1, "title": "Synthetic renamed"},
    ),
    Endpoint("DELETE", ITEM, permissions.DELETE, "quotation"),
    Endpoint("GET", f"{ITEM}/revisions", MEMBER, "quotation"),
    FirstRevision("GET", f"{OF_QUOTATION}/revisions/{{id}}", MEMBER, "quotation"),
    FirstRevision(
        "POST",
        f"{OF_QUOTATION}/revisions/{{id}}/pdf",
        MEMBER,
        "quotation",
        lambda _: {"language": "en"},
    ),
    Endpoint("POST", f"{ACTIONS}/submit", permissions.UPDATE, "quotation", _version),
    Endpoint("POST", f"{ACTIONS}/withdraw", permissions.UPDATE, "quotation", _version),
    Endpoint("POST", f"{ACTIONS}/send", permissions.UPDATE, "approved", _version),
    Endpoint("POST", f"{ACTIONS}/accept", permissions.UPDATE, "sent", _version, keyed=True),
    Endpoint("POST", f"{ACTIONS}/decline", permissions.UPDATE, "sent", _version),
    Endpoint("POST", f"{ACTIONS}/revise", permissions.UPDATE, "rejected", _version),
    Endpoint(
        "POST", f"{ITEM}/sections", permissions.UPDATE, "quotation", lambda _: {"title": "Synth"}
    ),
    Endpoint(
        "PATCH",
        f"{OF_QUOTATION}/sections/{{id}}",
        permissions.UPDATE,
        "section",
        lambda _: {"version": 1, "title": "Synthetic renamed"},
        parent="quotation",
    ),
    Endpoint(
        "DELETE",
        f"{OF_QUOTATION}/sections/{{id}}",
        permissions.UPDATE,
        "section",
        parent="quotation",
    ),
    Endpoint("POST", f"{ITEM}/lines", permissions.UPDATE, "quotation", _line),
    Endpoint(
        "PATCH",
        f"{OF_QUOTATION}/lines/{{id}}",
        permissions.UPDATE,
        "line",
        lambda _: {"version": 1, "quantity": "3"},
        parent="quotation",
    ),
    Endpoint(
        "DELETE", f"{OF_QUOTATION}/lines/{{id}}", permissions.UPDATE, "line", parent="quotation"
    ),
)
# Withdrawing needs an approval in progress, which `test_approval_api.py` starts.
NEEDS_AN_APPROVAL: Final = f"{ACTIONS}/withdraw"
