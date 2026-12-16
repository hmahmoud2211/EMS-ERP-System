"""Opaque keyset cursors (API_CONVENTIONS §5).

A cursor is base64url-encoded JSON holding the last row's sort values, its id, and a fingerprint of
the sort, filters, search, and whatever else the route reads. A cursor used with a different query
is rejected as invalid_cursor.
Cursors are not signed: the server re-applies organization and data-scope filters on every page,
so an edited cursor can move the page window but never widen access.
"""

import base64
import binascii
import hashlib
import json
import uuid
from collections.abc import Mapping, Sequence
from typing import Any

from app.core.exceptions import AppError, ErrorCode
from app.shared.services.query.list_query import CursorPosition, FilterCondition, SortTerm
from app.shared.services.query.values import InvalidValueError, from_cursor_value, to_cursor_value

MAX_CURSOR_LENGTH = 2048


def query_fingerprint(
    sort: Sequence[SortTerm],
    conditions: Sequence[FilterCondition],
    search: str | None,
    others: Mapping[str, Sequence[str]],
) -> str:
    canonical = {
        "sort": [[term.field.name, term.descending] for term in sort],
        "filters": sorted(
            [
                condition.field.name,
                str(condition.operator),
                sorted(str(to_cursor_value(value)) for value in condition.values),
            ]
            for condition in conditions
        ),
        "search": search,
        "others": dict(others),
    }
    digest = hashlib.sha256(json.dumps(canonical, sort_keys=True).encode()).hexdigest()
    return digest[:16]


def encode_cursor(values: Sequence[Any], row_id: uuid.UUID, fingerprint: str) -> str:
    payload = {
        "v": [to_cursor_value(value) for value in values],
        "id": str(row_id),
        "f": fingerprint,
    }
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode_cursor(cursor: str, sort: Sequence[SortTerm], fingerprint: str) -> CursorPosition:
    invalid = AppError(ErrorCode.INVALID_CURSOR)
    if not cursor or len(cursor) > MAX_CURSOR_LENGTH:
        raise invalid
    try:
        payload = json.loads(base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)))
    except (binascii.Error, UnicodeDecodeError, ValueError) as exc:
        raise invalid from exc
    if not isinstance(payload, dict) or payload.get("f") != fingerprint:
        raise invalid
    raw_values, raw_id = payload.get("v"), payload.get("id")
    if (
        not isinstance(raw_values, list)
        or len(raw_values) != len(sort)
        or not isinstance(raw_id, str)
    ):
        raise invalid
    try:
        values = tuple(
            _decode_value(term, value) for term, value in zip(sort, raw_values, strict=True)
        )
        return CursorPosition(values=values, id=uuid.UUID(raw_id))
    except (InvalidValueError, ValueError) as exc:
        raise invalid from exc


def _decode_value(term: SortTerm, value: Any) -> Any:
    if value is None:
        if not term.field.nullable:
            msg = "null value for a non-nullable sort field"
            raise InvalidValueError(msg)
        return None
    return from_cursor_value(term.field.type, value)
