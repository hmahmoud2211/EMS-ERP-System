"""List-endpoint specifications of the contracts module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.models import Contract
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_UUID, _DATE, _DATETIME = FieldType.UUID, FieldType.DATE, FieldType.DATETIME

CONTRACT_SPEC: Final = QuerySpec(
    tiebreaker=Contract.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("status", Contract.status, FieldType.CHOICE, choices=tuple(ContractStatus)),
        FilterField("customer_id", Contract.customer_id, _UUID),
        FilterField("opportunity_id", Contract.opportunity_id, _UUID, nullable=True),
        FilterField("owner_user_id", Contract.owner_user_id, _UUID),
        FilterField("quotation_id", Contract.quotation_id, _UUID, nullable=True),
        FilterField("tender_id", Contract.tender_id, _UUID, nullable=True),
        FilterField("starts_on", Contract.starts_on, _DATE, nullable=True),
        FilterField("ends_on", Contract.ends_on, _DATE, nullable=True),
        FilterField("created_at", Contract.created_at, _DATETIME),
    ),
    sorts=(
        SortField("created_at", Contract.created_at, _DATETIME),
        SortField("updated_at", Contract.updated_at, _DATETIME),
        SortField("number", Contract.number, FieldType.STRING),
        SortField("title", Contract.title, FieldType.STRING),
        SortField("value", Contract.value, FieldType.DECIMAL),
    ),
    search_columns=(Contract.number, Contract.title),
    allow_total=True,
)
