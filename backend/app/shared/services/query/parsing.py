"""Parses list query parameters against a QuerySpec (API_CONVENTIONS §5 and §6).

Every problem is collected and reported at once as 400 invalid_query_parameter.
"""

from collections.abc import Collection, Iterable

from starlette.datastructures import QueryParams

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.shared.services.query.cursor import decode_cursor, query_fingerprint
from app.shared.services.query.list_query import (
    DEFAULT_LIMIT,
    MAX_LIMIT,
    FilterCondition,
    ListQuery,
    SortTerm,
)
from app.shared.services.query.spec import MULTI_VALUE_OPERATORS, FieldType, Operator, QuerySpec
from app.shared.services.query.values import InvalidValueError, parse_value

RESERVED_PARAMETERS = frozenset({"limit", "cursor", "sort", "q", "include_total"})
MAX_VALUES_PER_FILTER = 50
MIN_SEARCH_LENGTH = 2
MAX_SEARCH_LENGTH = 100


class _Errors(list[ErrorDetail]):
    def add(self, name: str, code: FieldErrorCode, **params: object) -> None:
        self.append(field_detail(name, code, params))


def _single(name: str, values: list[str], errors: _Errors) -> str | None:
    if len(values) > 1:
        errors.add(name, FieldErrorCode.INVALID_FORMAT, max_values=1)
        return None
    return values[0] if values else None


def _parse_limit(raw: str | None, errors: _Errors) -> int:
    if raw is None:
        return DEFAULT_LIMIT
    if not raw.isdigit() or not 1 <= int(raw) <= MAX_LIMIT:
        errors.add("limit", FieldErrorCode.OUT_OF_RANGE, ge=1, le=MAX_LIMIT)
        return DEFAULT_LIMIT
    return int(raw)


def _parse_sort(spec: QuerySpec, raw: str | None, errors: _Errors) -> tuple[SortTerm, ...]:
    names = raw.split(",") if raw else list(spec.default_sort)
    terms: list[SortTerm] = []
    for name in names:
        field = spec.sorts_by_name.get(name.removeprefix("-"))
        if field is None or any(term.field is field for term in terms):
            errors.add("sort", FieldErrorCode.INVALID_CHOICE, choices=sorted(spec.sorts_by_name))
            continue
        terms.append(SortTerm(field=field, descending=name.startswith("-")))
    return tuple(terms)


def _parse_search(spec: QuerySpec, raw: str | None, errors: _Errors) -> str | None:
    if raw is None:
        return None
    if not spec.search_columns:
        errors.add("q", FieldErrorCode.UNKNOWN_FIELD)
        return None
    term = raw.strip()
    if len(term) < MIN_SEARCH_LENGTH:
        errors.add("q", FieldErrorCode.TOO_SHORT, min_length=MIN_SEARCH_LENGTH)
    elif len(term) > MAX_SEARCH_LENGTH:
        errors.add("q", FieldErrorCode.TOO_LONG, max_length=MAX_SEARCH_LENGTH)
    else:
        return term
    return None


def _parse_include_total(spec: QuerySpec, raw: str | None, errors: _Errors) -> bool:
    if raw is None:
        return False
    if not spec.allow_total:
        errors.add("include_total", FieldErrorCode.UNKNOWN_FIELD)
    elif raw not in {"true", "false"}:
        errors.add("include_total", FieldErrorCode.INVALID_FORMAT)
    return spec.allow_total and raw == "true"


def _parse_filter(
    spec: QuerySpec, key: str, raw_values: list[str], errors: _Errors
) -> FilterCondition | None:
    name, _, suffix = key.partition("__")
    field = spec.filters_by_name.get(name)
    operator = Operator(suffix) if suffix in Operator else (Operator.EQ if not suffix else None)
    if field is None or operator is None or operator not in field.allowed_operators():
        errors.add(key, FieldErrorCode.UNKNOWN_FIELD)
        return None
    max_values = MAX_VALUES_PER_FILTER if operator in MULTI_VALUE_OPERATORS else 1
    if len(raw_values) > max_values:
        errors.add(key, FieldErrorCode.INVALID_FORMAT, max_values=max_values)
        return None
    value_type = FieldType.BOOLEAN if operator is Operator.ISNULL else field.type
    try:
        values = tuple(parse_value(value_type, raw, field.choices) for raw in raw_values)
    except InvalidValueError:
        code = FieldErrorCode.INVALID_CHOICE if value_type is FieldType.CHOICE else None
        params = {"choices": list(field.choices)} if code else {}
        errors.add(key, code or FieldErrorCode.INVALID_FORMAT, **params)
        return None
    return FilterCondition(field=field, operator=operator, values=values)


def _group(params: QueryParams, besides: Collection[str]) -> Iterable[tuple[str, list[str]]]:
    others = RESERVED_PARAMETERS.union(besides)
    keys = dict.fromkeys(key for key, _ in params.multi_items() if key not in others)
    return ((key, params.getlist(key)) for key in keys)


def parse_list_query(
    spec: QuerySpec, params: QueryParams, besides: Collection[str] = ()
) -> ListQuery:
    """`besides`: parameters that the route reads itself. A cursor belongs to their values too."""
    errors = _Errors()
    limit = _parse_limit(_single("limit", params.getlist("limit"), errors), errors)
    sort = _parse_sort(spec, _single("sort", params.getlist("sort"), errors), errors)
    search = _parse_search(spec, _single("q", params.getlist("q"), errors), errors)
    raw_total = _single("include_total", params.getlist("include_total"), errors)
    include_total = _parse_include_total(spec, raw_total, errors)
    cursor = _single("cursor", params.getlist("cursor"), errors)
    conditions = [
        _parse_filter(spec, key, values, errors) for key, values in _group(params, besides)
    ]
    if errors:
        raise AppError(ErrorCode.INVALID_QUERY_PARAMETER, details=errors)

    valid_conditions = tuple(condition for condition in conditions if condition is not None)
    others = {name: params.getlist(name) for name in besides}
    fingerprint = query_fingerprint(sort, valid_conditions, search, others)
    return ListQuery(
        spec=spec,
        conditions=valid_conditions,
        sort=sort,
        limit=limit,
        search=search,
        include_total=include_total,
        fingerprint=fingerprint,
        after=decode_cursor(cursor, sort, fingerprint) if cursor is not None else None,
    )
