"""Checks the module's services share (D-135)."""

from datetime import UTC, date, datetime

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode


def invalid(field: str, code: FieldErrorCode = FieldErrorCode.INVALID_REFERENCE) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])


def today() -> date:
    return datetime.now(UTC).date()


def day_of(day: date | None, earliest: date | None = None) -> date:
    """Today unless another is named: not in the future, and not before what it follows."""
    chosen = day or today()
    if chosen > today() or (earliest is not None and chosen < earliest):
        raise invalid("on", FieldErrorCode.OUT_OF_RANGE)
    return chosen


def check_plan(starts_on: date | None, due_on: date | None) -> None:
    if starts_on is not None and due_on is not None and due_on < starts_on:
        raise invalid("due_on", FieldErrorCode.OUT_OF_RANGE)
