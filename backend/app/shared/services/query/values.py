"""Parses query-string values and cursor values into typed Python values (API_CONVENTIONS §10)."""

import re
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from app.shared.services.query.spec import FieldType

MAX_STRING_LENGTH = 255
_INTEGER = re.compile(r"-?\d{1,18}")
_DECIMAL = re.compile(r"-?\d{1,15}(\.\d{1,8})?")


class InvalidValueError(ValueError):
    pass


def parse_value(field_type: FieldType, raw: str, choices: tuple[str, ...] = ()) -> Any:
    """Parses one query-string value. Raises InvalidValueError when it doesn't fit the type."""
    try:
        return _PARSERS[field_type](raw, choices)
    except InvalidValueError:
        raise
    except ValueError as exc:
        raise InvalidValueError(str(exc)) from exc


def _parse_string(raw: str, _: tuple[str, ...]) -> str:
    if len(raw) > MAX_STRING_LENGTH:
        msg = "too long"
        raise InvalidValueError(msg)
    return raw


def _parse_integer(raw: str, _: tuple[str, ...]) -> int:
    if not _INTEGER.fullmatch(raw):
        msg = "not an integer"
        raise InvalidValueError(msg)
    return int(raw)


def _parse_decimal(raw: str, _: tuple[str, ...]) -> Decimal:
    # Plain decimal strings only: no exponent, no thousands separators.
    if not _DECIMAL.fullmatch(raw):
        msg = "not a plain decimal string"
        raise InvalidValueError(msg)
    return Decimal(raw)


def _parse_boolean(raw: str, _: tuple[str, ...]) -> bool:
    if raw not in {"true", "false"}:
        msg = "must be true or false"
        raise InvalidValueError(msg)
    return raw == "true"


def _parse_date(raw: str, _: tuple[str, ...]) -> date:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        msg = "must be YYYY-MM-DD"
        raise InvalidValueError(msg)
    return date.fromisoformat(raw)


def _parse_datetime(raw: str, _: tuple[str, ...]) -> datetime:
    value = datetime.fromisoformat(raw)
    if value.tzinfo is None:
        msg = "must include a timezone, e.g. Z"
        raise InvalidValueError(msg)
    return value.astimezone(UTC)


def _parse_uuid(raw: str, _: tuple[str, ...]) -> uuid.UUID:
    return uuid.UUID(raw)


def _parse_choice(raw: str, choices: tuple[str, ...]) -> str:
    if raw not in choices:
        msg = "not an allowed choice"
        raise InvalidValueError(msg)
    return raw


_PARSERS = {
    FieldType.STRING: _parse_string,
    FieldType.INTEGER: _parse_integer,
    FieldType.DECIMAL: _parse_decimal,
    FieldType.BOOLEAN: _parse_boolean,
    FieldType.DATE: _parse_date,
    FieldType.DATETIME: _parse_datetime,
    FieldType.UUID: _parse_uuid,
    FieldType.CHOICE: _parse_choice,
    FieldType.STRING_LIST: _parse_string,
}


def to_cursor_value(value: Any) -> Any:
    """Serializes a sort value for the cursor. JSON numbers are used only for ints and booleans."""
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return format(value, "f")  # Never an exponent, which the decimal parser rejects.
    return str(value)  # UUID


def from_cursor_value(field_type: FieldType, value: Any) -> Any:
    """Reverses to_cursor_value for a field of the given type."""
    if field_type is FieldType.BOOLEAN and isinstance(value, bool):
        return value
    if field_type is FieldType.INTEGER and isinstance(value, int) and not isinstance(value, bool):
        return value
    if not isinstance(value, str):
        msg = "unexpected cursor value type"
        raise InvalidValueError(msg)
    if field_type in {FieldType.STRING, FieldType.CHOICE}:
        return value
    return parse_value(field_type, value)
