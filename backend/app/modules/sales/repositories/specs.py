"""List-endpoint specifications of the sales module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.sales.enums import RevisionStatus
from app.modules.sales.models import Quotation
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_UUID, _DATETIME = FieldType.UUID, FieldType.DATETIME

# The status is the current revision's.
QUOTATION_SPEC: Final = QuerySpec(
    tiebreaker=Quotation.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", Quotation.status, FieldType.CHOICE, choices=tuple(RevisionStatus)),
        FilterField("customer_id", Quotation.customer_id, _UUID),
        FilterField("opportunity_id", Quotation.opportunity_id, _UUID, nullable=True),
        FilterField("owner_user_id", Quotation.owner_user_id, _UUID),
        FilterField("created_at", Quotation.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", Quotation.created_at, _DATETIME),
        SortField("updated_at", Quotation.updated_at, _DATETIME),
        SortField("number", Quotation.number, FieldType.STRING),
        SortField("title", Quotation.title, FieldType.STRING),
    ),
    search_columns=(Quotation.number, Quotation.title),
    allow_total=True,
)
