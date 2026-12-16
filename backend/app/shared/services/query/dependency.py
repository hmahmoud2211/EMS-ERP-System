"""FastAPI integration: parses a QuerySpec from the request and documents it in OpenAPI.

Usage in a router:

    branch_list_query = ListQueryDependency(BRANCH_QUERY_SPEC)

    @router.get("", name="organizations_list_branches",
                openapi_extra=branch_list_query.openapi_extra)
    async def list_branches(query: Annotated[ListQuery, Depends(branch_list_query)]) -> ...
"""

from dataclasses import dataclass
from typing import Any

from fastapi import Request

from app.shared.services.query.list_query import DEFAULT_LIMIT, MAX_LIMIT, ListQuery
from app.shared.services.query.parsing import MAX_SEARCH_LENGTH, MIN_SEARCH_LENGTH, parse_list_query
from app.shared.services.query.spec import (
    MULTI_VALUE_OPERATORS,
    FieldType,
    FilterField,
    Operator,
    QuerySpec,
)
from app.shared.services.query.values import MAX_STRING_LENGTH

_TYPE_SCHEMAS: dict[FieldType, dict[str, Any]] = {
    FieldType.STRING: {"type": "string", "maxLength": MAX_STRING_LENGTH},
    FieldType.INTEGER: {"type": "integer"},
    FieldType.DECIMAL: {"type": "string", "format": "decimal", "pattern": r"^-?\d+(\.\d+)?$"},
    FieldType.BOOLEAN: {"type": "boolean"},
    FieldType.DATE: {"type": "string", "format": "date"},
    FieldType.DATETIME: {"type": "string", "format": "date-time"},
    FieldType.UUID: {"type": "string", "format": "uuid"},
    FieldType.CHOICE: {"type": "string"},
    FieldType.STRING_LIST: {"type": "string", "maxLength": MAX_STRING_LENGTH},
}


def _query_parameter(name: str, schema: dict[str, Any], description: str) -> dict[str, Any]:
    return {
        "name": name,
        "in": "query",
        "required": False,
        "schema": schema,
        "description": description,
    }


def _filter_parameters(field: FilterField) -> list[dict[str, Any]]:
    base = dict(_TYPE_SCHEMAS[field.type])
    if field.choices:
        base["enum"] = list(field.choices)
    parameters = []
    for operator in sorted(field.allowed_operators()):
        name = field.name if operator is Operator.EQ else f"{field.name}__{operator}"
        if operator is Operator.ISNULL:
            schema: dict[str, Any] = {"type": "boolean"}
        elif operator in MULTI_VALUE_OPERATORS:
            schema = {"type": "array", "items": base}
        else:
            schema = base
        parameter = _query_parameter(name, schema, f"Filter: {field.name} {operator}")
        if schema.get("type") == "array":
            parameter |= {"style": "form", "explode": True}
        parameters.append(parameter)
    return parameters


@dataclass(frozen=True)
class ListQueryDependency:
    spec: QuerySpec
    # Query parameters that the route declares itself, such as the date of a board.
    besides: tuple[str, ...] = ()

    def __call__(self, request: Request) -> ListQuery:
        return parse_list_query(self.spec, request.query_params, self.besides)

    @property
    def openapi_extra(self) -> dict[str, Any]:
        spec = self.spec
        sorts = ", ".join(sorted(spec.sorts_by_name))
        parameters = [
            _query_parameter(
                "limit",
                {"type": "integer", "minimum": 1, "maximum": MAX_LIMIT, "default": DEFAULT_LIMIT},
                "Page size",
            ),
            _query_parameter("cursor", {"type": "string"}, "Opaque value from page.next_cursor"),
            _query_parameter(
                "sort",
                {"type": "string", "default": ",".join(spec.default_sort)},
                f"Comma-separated; prefix '-' for descending. Allowed: {sorts}",
            ),
        ]
        if spec.search_columns:
            search_schema = {
                "type": "string",
                "minLength": MIN_SEARCH_LENGTH,
                "maxLength": MAX_SEARCH_LENGTH,
            }
            parameters.append(_query_parameter("q", search_schema, "Free-text search"))
        if spec.allow_total:
            total_schema = {"type": "boolean", "default": False}
            parameters.append(_query_parameter("include_total", total_schema, "Include page.total"))
        for field in spec.filters:
            parameters.extend(_filter_parameters(field))
        return {"parameters": parameters}
