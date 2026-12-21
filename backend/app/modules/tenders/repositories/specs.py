"""List-endpoint specifications of the tenders module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.tenders.enums import DeadlineKind, TenderKind, TenderStatus
from app.modules.tenders.models import Tender, TenderDeadline
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_UUID, _DATETIME = FieldType.UUID, FieldType.DATETIME

TENDER_SPEC: Final = QuerySpec(
    tiebreaker=Tender.id,
    default_sort=("submission_due_at",),
    filters=(
        FilterField("status", Tender.status, FieldType.CHOICE, choices=tuple(TenderStatus)),
        FilterField("kind", Tender.kind, FieldType.CHOICE, choices=tuple(TenderKind)),
        FilterField("customer_id", Tender.customer_id, _UUID),
        FilterField("opportunity_id", Tender.opportunity_id, _UUID, nullable=True),
        FilterField("owner_user_id", Tender.owner_user_id, _UUID),
        FilterField("submission_due_at", Tender.submission_due_at, _DATETIME),
        FilterField("created_at", Tender.created_at, _DATETIME),
    ),
    sorts=(
        SortField("submission_due_at", Tender.submission_due_at, _DATETIME),
        SortField("created_at", Tender.created_at, _DATETIME),
        SortField("updated_at", Tender.updated_at, _DATETIME),
        SortField("number", Tender.number, FieldType.STRING),
        SortField("title", Tender.title, FieldType.STRING),
    ),
    search_columns=(Tender.number, Tender.title, Tender.reference),
    allow_total=True,
)

# Every tender's that the caller sees, such as those of the coming weeks.
DEADLINE_SPEC: Final = QuerySpec(
    tiebreaker=TenderDeadline.id,
    default_sort=("due_at",),
    filters=(
        FilterField("due_at", TenderDeadline.due_at, _DATETIME),
        FilterField("kind", TenderDeadline.kind, FieldType.CHOICE, choices=tuple(DeadlineKind)),
        FilterField("tender_id", TenderDeadline.tender_id, _UUID),
        FilterField("status", Tender.status, FieldType.CHOICE, choices=tuple(TenderStatus)),
    ),
    sorts=(SortField("due_at", TenderDeadline.due_at, _DATETIME),),
)
