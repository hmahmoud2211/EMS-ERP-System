"""List-endpoint specifications of the CRM module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.crm.enums import (
    ActivityKind,
    ActivityStatus,
    CustomerKind,
    LeadStatus,
    StageOutcome,
)
from app.modules.crm.models import (
    CatalogEntry,
    CrmActivity,
    Customer,
    CustomerRating,
    Lead,
    Opportunity,
)
from app.modules.organizations.interface import RecordStatus
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STRING, _CHOICE, _UUID, _DATETIME = (
    FieldType.STRING,
    FieldType.CHOICE,
    FieldType.UUID,
    FieldType.DATETIME,
)


def catalog_spec(model: type[CatalogEntry]) -> QuerySpec:
    """Of a list that the organization sets up."""
    return QuerySpec(
        tiebreaker=model.id,
        default_sort=("name_en", "name_ar"),
        filters=(FilterField("active", model.active, FieldType.BOOLEAN),),
        sorts=(
            SortField("name_en", model.name_en, _STRING, nullable=True),
            SortField("name_ar", model.name_ar, _STRING, nullable=True),
        ),
        search_columns=(model.name_en, model.name_ar),
    )


CUSTOMER_SPEC: Final = QuerySpec(
    tiebreaker=Customer.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", Customer.status, _CHOICE, choices=tuple(RecordStatus)),
        FilterField("kind", Customer.kind, _CHOICE, choices=tuple(CustomerKind)),
        FilterField("segment_id", Customer.segment_id, _UUID, nullable=True),
        FilterField("owner_user_id", Customer.owner_user_id, _UUID),
        FilterField("country_code", Customer.country_code, _STRING, nullable=True),
        FilterField("created_at", Customer.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", Customer.created_at, _DATETIME),
        SortField("updated_at", Customer.updated_at, _DATETIME),
        SortField("number", Customer.number, _STRING),
        SortField("name_en", Customer.name_en, _STRING, nullable=True),
        SortField("name_ar", Customer.name_ar, _STRING, nullable=True),
    ),
    search_columns=(
        *(Customer.number, Customer.name_en, Customer.name_ar),
        *(Customer.tax_registration_no, Customer.phone, Customer.email),
    ),
    allow_total=True,
)

# The last answer first.
RATING_SPEC: Final = QuerySpec(
    tiebreaker=CustomerRating.id,
    default_sort=("-rated_on",),
    sorts=(SortField("rated_on", CustomerRating.rated_on, FieldType.DATE),),
)

LEAD_SPEC: Final = QuerySpec(
    tiebreaker=Lead.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", Lead.status, _CHOICE, choices=tuple(LeadStatus)),
        FilterField("source_id", Lead.source_id, _UUID, nullable=True),
        FilterField("owner_user_id", Lead.owner_user_id, _UUID),
        FilterField("customer_id", Lead.customer_id, _UUID, nullable=True),
        FilterField("created_at", Lead.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", Lead.created_at, _DATETIME),
        SortField("updated_at", Lead.updated_at, _DATETIME),
        SortField("subject", Lead.subject, _STRING),
    ),
    search_columns=(
        *(Lead.number, Lead.subject, Lead.company_name, Lead.contact_name),
        *(Lead.phone, Lead.email),
    ),
    allow_total=True,
)

OPPORTUNITY_SPEC: Final = QuerySpec(
    tiebreaker=Opportunity.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("outcome", Opportunity.outcome, _CHOICE, choices=tuple(StageOutcome)),
        FilterField("stage_id", Opportunity.stage_id, _UUID),
        FilterField("owner_user_id", Opportunity.owner_user_id, _UUID),
        FilterField("customer_id", Opportunity.customer_id, _UUID),
        FilterField("source_id", Opportunity.source_id, _UUID, nullable=True),
        FilterField("lost_reason_id", Opportunity.lost_reason_id, _UUID, nullable=True),
        FilterField(
            "expected_close_on", Opportunity.expected_close_on, FieldType.DATE, nullable=True
        ),
        FilterField("closed_at", Opportunity.closed_at, _DATETIME, nullable=True),
    ),
    sorts=(
        SortField("created_at", Opportunity.created_at, _DATETIME),
        SortField("updated_at", Opportunity.updated_at, _DATETIME),
        SortField("title", Opportunity.title, _STRING),
        SortField("probability", Opportunity.probability, FieldType.DECIMAL),
        SortField(
            "expected_close_on", Opportunity.expected_close_on, FieldType.DATE, nullable=True
        ),
    ),
    search_columns=(Opportunity.number, Opportunity.title),
    allow_total=True,
)

# A window of the calendar is `scheduled_at__gte=<its start>&scheduled_at__lt=<its end>`.
ACTIVITY_SPEC: Final = QuerySpec(
    tiebreaker=CrmActivity.id,
    default_sort=("-scheduled_at",),
    filters=(
        FilterField("status", CrmActivity.status, _CHOICE, choices=tuple(ActivityStatus)),
        FilterField("kind", CrmActivity.kind, _CHOICE, choices=tuple(ActivityKind)),
        FilterField("owner_user_id", CrmActivity.owner_user_id, _UUID),
        FilterField("customer_id", CrmActivity.customer_id, _UUID, nullable=True),
        FilterField("lead_id", CrmActivity.lead_id, _UUID, nullable=True),
        FilterField("opportunity_id", CrmActivity.opportunity_id, _UUID, nullable=True),
        FilterField("scheduled_at", CrmActivity.scheduled_at, _DATETIME),
    ),
    sorts=(SortField("scheduled_at", CrmActivity.scheduled_at, _DATETIME),),
    search_columns=(CrmActivity.subject,),
    allow_total=True,
)
