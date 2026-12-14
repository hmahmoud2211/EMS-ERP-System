"""Shared list-query helpers: allowlisted filters, sorting, search, and keyset pagination (P1-07).

Router: `ListQueryDependency(SPEC)` parses and validates the query string into a ListQuery.
Repository: `await paginate(session, scoped_statement, query)` returns a Page.
Router: `ListResponse[ItemSchema].from_page(page, ItemSchema)` builds the response body.
"""

from app.shared.services.query.dependency import ListQueryDependency
from app.shared.services.query.list_query import ListQuery
from app.shared.services.query.pagination import Page, apply_filters, paginate
from app.shared.services.query.parsing import parse_list_query
from app.shared.services.query.spec import FieldType, FilterField, Operator, QuerySpec, SortField

__all__ = [
    "FieldType",
    "FilterField",
    "ListQuery",
    "ListQueryDependency",
    "Operator",
    "Page",
    "QuerySpec",
    "SortField",
    "apply_filters",
    "paginate",
    "parse_list_query",
]
