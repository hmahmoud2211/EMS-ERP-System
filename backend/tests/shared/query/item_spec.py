"""A QuerySpec over the synthetic QueryItem table, covering every field type."""

from starlette.datastructures import QueryParams

from app.shared.services.query import (
    FieldType,
    FilterField,
    ListQuery,
    QuerySpec,
    SortField,
    parse_list_query,
)
from tests.support.models import QueryItem

CATEGORIES = ("alpha", "beta", "gamma")

ITEM_SPEC = QuerySpec(
    tiebreaker=QueryItem.id,
    default_sort=("-created_at",),
    filters=(
        FilterField("name", QueryItem.name, FieldType.STRING),
        FilterField("category", QueryItem.category, FieldType.CHOICE, choices=CATEGORIES),
        FilterField("priority", QueryItem.priority, FieldType.INTEGER),
        FilterField("amount", QueryItem.amount, FieldType.DECIMAL),
        FilterField("due_on", QueryItem.due_on, FieldType.DATE, nullable=True),
        FilterField("is_active", QueryItem.is_active, FieldType.BOOLEAN),
        FilterField("created_at", QueryItem.created_at, FieldType.DATETIME),
        FilterField("id", QueryItem.id, FieldType.UUID),
        FilterField("tag", QueryItem.tags, FieldType.STRING_LIST),
    ),
    sorts=(
        SortField("created_at", QueryItem.created_at, FieldType.DATETIME),
        SortField("name", QueryItem.name, FieldType.STRING),
        SortField("priority", QueryItem.priority, FieldType.INTEGER),
        SortField("amount", QueryItem.amount, FieldType.DECIMAL),
        SortField("due_on", QueryItem.due_on, FieldType.DATE, nullable=True),
        SortField("is_active", QueryItem.is_active, FieldType.BOOLEAN),
    ),
    search_columns=(QueryItem.name,),
    allow_total=True,
)

PLAIN_SPEC = QuerySpec(
    tiebreaker=QueryItem.id,
    default_sort=("name",),
    sorts=(SortField("name", QueryItem.name, FieldType.STRING),),
)


def parse(*pairs: tuple[str, str], spec: QuerySpec = ITEM_SPEC) -> ListQuery:
    return parse_list_query(spec, QueryParams(list(pairs)))
