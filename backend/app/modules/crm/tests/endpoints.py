"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are a colleague's, so a scope decides whether the caller reaches them.
"""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.crm import permissions
from app.modules.crm.models import LeadSource, LostReason
from app.modules.crm.tests.support import (
    ACTIVITIES,
    CUSTOMERS,
    LEADS,
    LONG_AGO,
    LOST_REASONS,
    OPPORTUNITIES,
    SEGMENTS,
    SOURCES,
    STAGES,
    SalesOffice,
)
from tests.support.api import Endpoint

ITEM: Final = f"{CUSTOMERS}/{{id}}"
CUSTOMER_IMPORTS: Final = "/api/v1/customer-imports"
# What the import endpoints are given: the test that expects them to succeed uploads it first.
IMPORT_FILE_ID: Final = uuid.uuid7()
OF_CUSTOMER: Final = f"{CUSTOMERS}/{{parent}}"


@dataclass(frozen=True)
class CrmRecords:
    customer_id: uuid.UUID
    idle_customer_id: uuid.UUID
    contact_id: uuid.UUID
    rating_id: uuid.UUID
    segment_id: uuid.UUID
    source_id: uuid.UUID
    lost_reason_id: uuid.UUID
    lead_id: uuid.UUID
    lost_lead_id: uuid.UUID
    opportunity_id: uuid.UUID
    activity_id: uuid.UUID
    done_activity_id: uuid.UUID
    stage_id: uuid.UUID
    other_stage_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> CrmRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return CrmRecords(*[uuid.uuid7() for _ in fields(CrmRecords)])


async def crm_records(office: SalesOffice, owner: Person) -> CrmRecords:
    customer_id = await office.customer(owner)
    stages = await office.stages()
    # Activities of their own records: deleting the lead, or the customer, finds nothing in its way.
    done = {"status": "done", "done_at": LONG_AGO}
    return CrmRecords(
        customer_id=customer_id,
        idle_customer_id=await office.customer(owner, status="inactive"),
        contact_id=await office.contact(customer_id),
        rating_id=await office.rating(customer_id),
        segment_id=await office.entry(),
        source_id=await office.entry(LeadSource),
        lost_reason_id=await office.entry(LostReason),
        lead_id=await office.lead(owner),
        lost_lead_id=await office.lead(owner, status="disqualified", disqualified_reason="No"),
        opportunity_id=await office.opportunity(owner),
        activity_id=await office.activity(owner),
        done_activity_id=await office.activity(owner, **done),
        stage_id=stages["Negotiation"],
        other_stage_id=stages["Won"],
    )


type CrmEndpoint = Endpoint[CrmRecords]


def _version(_: CrmRecords) -> dict[str, Any]:
    return {"version": 1}


def _named(_: CrmRecords) -> dict[str, Any]:
    return {"name_en": f"Synthetic {uuid.uuid7().hex[-10:]}"}


def _renamed(records: CrmRecords) -> dict[str, Any]:
    return _named(records) | {"version": 1}


def _import_file(_: CrmRecords) -> dict[str, Any]:
    return {"file_id": str(IMPORT_FILE_ID)}


def _moved(records: CrmRecords) -> dict[str, Any]:
    return {"version": 1, "stage_id": str(records.other_stage_id)}


def _planned(records: CrmRecords) -> dict[str, Any]:
    when = "2026-12-01T09:00:00Z"
    return {"kind": "call", "subject": "Synthetic call", "scheduled_at": when}


LEAD: Final = f"{LEADS}/{{id}}"
OPPORTUNITY: Final = f"{OPPORTUNITIES}/{{id}}"
ACTIVITY: Final = f"{ACTIVITIES}/{{id}}"
# Those that belong to the records' customer, and so to its account manager.
OF_A_CUSTOMER: Final[tuple[CrmEndpoint, ...]] = (
    Endpoint("GET", CUSTOMERS, permissions.VIEW, "customer"),
    Endpoint("GET", ITEM, permissions.VIEW, "customer"),
    Endpoint("PATCH", ITEM, permissions.UPDATE, "customer", _renamed),
    Endpoint("DELETE", ITEM, permissions.DELETE, "customer"),
    Endpoint("POST", f"{ITEM}/actions/deactivate", permissions.UPDATE, "customer", _version),
    Endpoint("POST", f"{ITEM}/actions/activate", permissions.UPDATE, "idle_customer", _version),
    Endpoint("GET", f"{ITEM}/contacts", permissions.VIEW, "customer"),
    Endpoint(
        "POST",
        f"{ITEM}/contacts",
        permissions.UPDATE,
        "customer",
        lambda _: {"name": "Synthetic contact"},
    ),
    Endpoint(
        "PATCH",
        f"{OF_CUSTOMER}/contacts/{{id}}",
        permissions.UPDATE,
        "contact",
        lambda _: {"version": 1, "name": "Synthetic contact"},
        parent="customer",
    ),
    Endpoint(
        "DELETE",
        f"{OF_CUSTOMER}/contacts/{{id}}",
        permissions.UPDATE,
        "contact",
        parent="customer",
    ),
    Endpoint("GET", f"{ITEM}/ratings", permissions.VIEW, "customer"),
    Endpoint(
        "POST",
        f"{ITEM}/ratings",
        permissions.UPDATE,
        "customer",
        lambda _: {"score": 5, "rated_on": "2026-12-01"},
    ),
    Endpoint(
        "DELETE",
        f"{OF_CUSTOMER}/ratings/{{id}}",
        permissions.UPDATE,
        "rating",
        parent="customer",
    ),
)
# Those that belong to whoever follows up the lead, the opportunity, or the activity.
OF_A_REPRESENTATIVE: Final[tuple[CrmEndpoint, ...]] = (
    Endpoint("GET", LEADS, permissions.VIEW, "lead"),
    Endpoint("GET", LEAD, permissions.VIEW, "lead"),
    Endpoint(
        "PATCH", LEAD, permissions.UPDATE, "lead", lambda _: {"version": 1, "subject": "Changed"}
    ),
    Endpoint("DELETE", LEAD, permissions.DELETE, "lead"),
    Endpoint("POST", f"{LEAD}/actions/contact", permissions.UPDATE, "lead", _version),
    Endpoint("POST", f"{LEAD}/actions/qualify", permissions.CREATE, "lead", _version),
    Endpoint(
        "POST",
        f"{LEAD}/actions/disqualify",
        permissions.UPDATE,
        "lead",
        lambda _: {"version": 1, "reason": "Synthetic"},
    ),
    Endpoint("POST", f"{LEAD}/actions/reopen", permissions.UPDATE, "lost_lead", _version),
    Endpoint("GET", OPPORTUNITIES, permissions.VIEW, "opportunity"),
    Endpoint("GET", OPPORTUNITY, permissions.VIEW, "opportunity"),
    Endpoint(
        "PATCH",
        OPPORTUNITY,
        permissions.UPDATE,
        "opportunity",
        lambda _: {"version": 1, "title": "Changed"},
    ),
    Endpoint("DELETE", OPPORTUNITY, permissions.DELETE, "opportunity"),
    Endpoint("POST", f"{OPPORTUNITY}/actions/move", permissions.UPDATE, "opportunity", _moved),
    Endpoint("GET", f"{OPPORTUNITY}/stage-changes", permissions.VIEW, "opportunity"),
    Endpoint("GET", ACTIVITIES, permissions.VIEW, "activity"),
    Endpoint("GET", ACTIVITY, permissions.VIEW, "activity"),
    Endpoint(
        "PATCH",
        ACTIVITY,
        permissions.ACTIVITIES_MANAGE,
        "activity",
        lambda _: {"version": 1, "subject": "Changed"},
    ),
    Endpoint("DELETE", ACTIVITY, permissions.ACTIVITIES_MANAGE, "activity"),
    Endpoint(
        "POST",
        f"{ACTIVITY}/actions/complete",
        permissions.ACTIVITIES_MANAGE,
        "activity",
        _version,
    ),
    Endpoint(
        "POST",
        f"{ACTIVITY}/actions/reopen",
        permissions.ACTIVITIES_MANAGE,
        "done_activity",
        _version,
    ),
)
# The organization's lists: read with any grant, and changed with an organization-wide one.
OF_THE_ORGANIZATION: Final[tuple[CrmEndpoint, ...]] = (
    Endpoint("GET", SEGMENTS, permissions.VIEW, "segment"),
    Endpoint("POST", SEGMENTS, permissions.PIPELINE_MANAGE, "segment", _named),
    Endpoint("PATCH", f"{SEGMENTS}/{{id}}", permissions.PIPELINE_MANAGE, "segment", _renamed),
    Endpoint("GET", SOURCES, permissions.VIEW, "source"),
    Endpoint("POST", SOURCES, permissions.PIPELINE_MANAGE, "source", _named),
    Endpoint("PATCH", f"{SOURCES}/{{id}}", permissions.PIPELINE_MANAGE, "source", _renamed),
    Endpoint("GET", LOST_REASONS, permissions.VIEW, "lost_reason"),
    Endpoint("POST", LOST_REASONS, permissions.PIPELINE_MANAGE, "lost_reason", _named),
    Endpoint(
        "PATCH", f"{LOST_REASONS}/{{id}}", permissions.PIPELINE_MANAGE, "lost_reason", _renamed
    ),
    Endpoint("GET", STAGES, permissions.VIEW, "stage"),
    Endpoint(
        "POST",
        STAGES,
        permissions.PIPELINE_MANAGE,
        "stage",
        lambda records: _named(records) | {"probability": "30"},
    ),
    Endpoint("PATCH", f"{STAGES}/{{id}}", permissions.PIPELINE_MANAGE, "stage", _renamed),
)
CREATIONS: Final[tuple[CrmEndpoint, ...]] = (
    Endpoint("POST", CUSTOMERS, permissions.CREATE, "customer", _named),
    Endpoint(
        "POST", f"{CUSTOMER_IMPORTS}/actions/check", permissions.CREATE, "customer", _import_file
    ),
    Endpoint("POST", CUSTOMER_IMPORTS, permissions.CREATE, "customer", _import_file),
    Endpoint(
        "POST",
        LEADS,
        permissions.CREATE,
        "lead",
        lambda _: {"subject": "Synthetic need", "company_name": "Synthetic"},
    ),
    Endpoint(
        "POST",
        OPPORTUNITIES,
        permissions.CREATE,
        "opportunity",
        lambda records: {"title": "Synthetic", "customer_id": str(records.customer_id)},
    ),
    Endpoint(
        "POST",
        ACTIVITIES,
        permissions.ACTIVITIES_MANAGE,
        "activity",
        lambda records: _planned(records) | {"customer_id": str(records.customer_id)},
    ),
)
# These answer for the whole organization, or over many records.
OTHERS: Final[tuple[CrmEndpoint, ...]] = (
    Endpoint("GET", f"{OPPORTUNITIES}/summary", permissions.VIEW, "opportunity"),
    Endpoint(
        "POST",
        f"{STAGES}/actions/reorder",
        permissions.PIPELINE_MANAGE,
        "stage",
        lambda records: {"stage_ids": [str(records.stage_id)]},
    ),
)
OWNED: Final = (*OF_A_CUSTOMER, *OF_A_REPRESENTATIVE)
ENDPOINTS: Final = (*OWNED, *CREATIONS, *OF_THE_ORGANIZATION, *OTHERS)
