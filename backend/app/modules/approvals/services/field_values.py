"""Parses one dynamic-form value by its field's type (Rule §14, D-090), or raises `Invalid`.

How each type's value is sent and stored:

- text, email, phone: a string, trimmed. Time: `"HH:MM"`, 24-hour. Date: `"YYYY-MM-DD"`.
- number: a decimal string or an integer, stored as a decimal string.
- currency: `{"amount": "<decimal>", "currency": "EGP"}`, in one of the field's currencies, with at
  most that currency's minor units, never negative.
- date_range: `{"start": <date>, "end": <date>}`, the end not before the start.
- select and radio: one option's value. multi_select: a list of distinct option values.
- checkbox and switch: true or false.
- employee and department: an id. Whether the record is active is checked by the caller.
- file: a list of distinct file ids. Whether they may be the request's is for `request_files.py`.
"""

import re
import uuid
from collections.abc import Mapping
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Final

from pydantic import TypeAdapter, ValidationError

from app.core.exceptions import FieldErrorCode
from app.modules.approvals.enums import FieldType
from app.modules.approvals.schemas.forms import (
    CurrencyField,
    FileField,
    FormField,
    MultiSelectField,
    NumberField,
    RadioField,
    SelectField,
    TextField,
)
from app.shared.schemas.fields import Email, Phone

BOOLEAN_TYPES: Final = frozenset({FieldType.CHECKBOX, FieldType.SWITCH})
REFERENCE_TYPES: Final = frozenset({FieldType.EMPLOYEE, FieldType.DEPARTMENT})
_DATE: Final = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIME: Final = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_EMAIL: TypeAdapter[str] = TypeAdapter(Email)
_PHONE: TypeAdapter[str] = TypeAdapter(Phone)


class Invalid(Exception):  # noqa: N818  # Raised for a value, like ValueError.
    """`part` names the piece of a compound value at fault, such as `amount` or `end`."""

    def __init__(self, code: FieldErrorCode, part: str | None = None, **params: Any) -> None:
        super().__init__(code)
        self.code = code
        self.part = part
        self.params = params


def is_empty(value: Any) -> bool:
    if isinstance(value, str):
        return not value.strip()
    return value is None or value in ([], {})


def parse(field: FormField, value: Any, minor_units: Mapping[str, int]) -> Any:
    """The value as stored. `minor_units` gives the decimals of the field's currencies."""
    parsed: Any
    match field:
        case TextField():
            parsed = _text(field, value)
        case NumberField():
            parsed = format(_bounded(_decimal(value, field.decimals), field.min, field.max), "f")
        case CurrencyField():
            parsed = _money(field, value, minor_units)
        case SelectField() | RadioField():
            parsed = _option(field, value)
        case MultiSelectField():
            parsed = _options(field, value)
        case FileField():
            parsed = _files(field, value)
        case _:
            parsed = _simple(field.type, value)
    return parsed


def _simple(kind: FieldType, value: Any) -> Any:
    if kind in BOOLEAN_TYPES:
        if not isinstance(value, bool):
            raise Invalid(FieldErrorCode.INVALID_FORMAT)
        return value
    if kind in REFERENCE_TYPES:
        return _id(value)
    if kind is FieldType.DATE_RANGE:
        if not isinstance(value, dict) or set(value) != {"start", "end"}:
            raise Invalid(FieldErrorCode.INVALID_FORMAT)
        start, end = _date(value["start"], "start"), _date(value["end"], "end")
        if end < start:
            raise Invalid(FieldErrorCode.OUT_OF_RANGE, "end")
        return {"start": start.isoformat(), "end": end.isoformat()}
    if kind is FieldType.DATE:
        return _date(value).isoformat()
    text = _string(value)
    if kind is FieldType.TIME and _TIME.fullmatch(text) is None:
        raise Invalid(FieldErrorCode.INVALID_FORMAT)
    adapter = {FieldType.EMAIL: _EMAIL, FieldType.PHONE: _PHONE}.get(kind)
    if adapter is not None:
        try:
            return adapter.validate_python(text)
        except ValidationError:
            raise Invalid(FieldErrorCode.INVALID_FORMAT) from None
    return text


def _string(value: Any) -> str:
    if not isinstance(value, str):
        raise Invalid(FieldErrorCode.INVALID_FORMAT)
    return value.strip()


def _text(field: TextField, value: Any) -> str:
    text = _string(value)
    if len(text) > field.max_length:
        raise Invalid(FieldErrorCode.TOO_LONG, max_length=field.max_length)
    return text


def _id(value: Any) -> str:
    try:
        return str(uuid.UUID(_string(value)))
    except ValueError:
        raise Invalid(FieldErrorCode.INVALID_FORMAT) from None


def _date(value: Any, part: str | None = None) -> date:
    if not isinstance(value, str) or _DATE.fullmatch(value) is None:
        raise Invalid(FieldErrorCode.INVALID_FORMAT, part)
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise Invalid(FieldErrorCode.INVALID_FORMAT, part) from None


def _decimal(value: Any, decimals: int, part: str | None = None) -> Decimal:
    # Floats are refused: a decimal travels as a string (API_CONVENTIONS §10).
    if isinstance(value, bool) or not isinstance(value, str | int):
        raise Invalid(FieldErrorCode.INVALID_FORMAT, part)
    try:
        number = Decimal(str(value).strip())
    except InvalidOperation:
        raise Invalid(FieldErrorCode.INVALID_FORMAT, part) from None
    exponent = number.as_tuple().exponent
    if not number.is_finite() or not isinstance(exponent, int) or -exponent > decimals:
        raise Invalid(FieldErrorCode.INVALID_FORMAT, part, decimals=decimals)
    return number


def _bounded(
    number: Decimal, low: Decimal | None, high: Decimal | None, part: str | None = None
) -> Decimal:
    if (low is not None and number < low) or (high is not None and number > high):
        params = {"min": format(low, "f") if low is not None else None}
        params["max"] = format(high, "f") if high is not None else None
        raise Invalid(FieldErrorCode.OUT_OF_RANGE, part, **params)
    return number


def _money(field: CurrencyField, value: Any, minor_units: Mapping[str, int]) -> dict[str, str]:
    if not isinstance(value, dict) or set(value) != {"amount", "currency"}:
        raise Invalid(FieldErrorCode.INVALID_FORMAT)
    currency = value["currency"]
    if currency not in field.currencies or currency not in minor_units:
        raise Invalid(FieldErrorCode.INVALID_CHOICE, "currency")
    amount = _decimal(value["amount"], minor_units[currency], "amount")
    low = max(field.min, Decimal(0)) if field.min is not None else Decimal(0)
    return {"amount": format(_bounded(amount, low, field.max, "amount"), "f"), "currency": currency}


def _option(field: SelectField | RadioField, value: Any) -> str:
    if not isinstance(value, str) or value not in {option.value for option in field.options}:
        raise Invalid(FieldErrorCode.INVALID_CHOICE)
    return value


def _options(field: MultiSelectField, value: Any) -> list[str]:
    allowed = {option.value for option in field.options}
    if not isinstance(value, list) or len(set(map(str, value))) != len(value):
        raise Invalid(FieldErrorCode.INVALID_FORMAT)
    if not all(isinstance(item, str) and item in allowed for item in value):
        raise Invalid(FieldErrorCode.INVALID_CHOICE)
    if field.max_items is not None and len(value) > field.max_items:
        raise Invalid(FieldErrorCode.OUT_OF_RANGE, max_items=field.max_items)
    return list(value)


def _files(field: FileField, value: Any) -> list[str]:
    ids = [_id(item) for item in value] if isinstance(value, list) else []
    if not ids or len(set(ids)) != len(ids):
        raise Invalid(FieldErrorCode.INVALID_FORMAT)
    if len(ids) > field.max_files:
        raise Invalid(FieldErrorCode.OUT_OF_RANGE, max_files=field.max_files)
    return ids
