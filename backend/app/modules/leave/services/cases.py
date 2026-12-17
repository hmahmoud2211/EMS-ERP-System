"""A leave as it arrives in a request (D-107): its type, and the days it may be for."""

import uuid
from datetime import date, timedelta
from typing import Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.leave.counting import LeaveSpan
from app.modules.leave.models import LeaveType
from app.modules.leave.schemas.requests import LeaveAsked
from app.modules.leave.services.assessing import LeaveAssessor, LeaveCase
from app.shared.services.records import ReferenceCheck, found

MAX_LEAVE: Final = timedelta(days=366)


async def case_of(
    assessor: LeaveAssessor,
    employee_id: uuid.UUID,
    asked: LeaveAsked,
    *,
    has_document: bool,
    request_id: uuid.UUID | None = None,
) -> LeaveCase:
    """`422` for a type that can't be chosen, a half day of one that has none, and days that are
    out of order, longer than a year, or beyond the next leave year."""
    references = ReferenceCheck()
    leave_type = (await assessor.accounts.types()).get(asked.leave_type_id)
    references.check("leave_type_id", leave_type)
    references.raise_if_any()
    span = LeaveSpan(asked.starts_on, asked.ends_on, asked.starts_midday, asked.ends_midday)
    _check_halves(span, found(leave_type))
    latest = min(asked.starts_on + MAX_LEAVE, assessor.clock.last_day)
    _check_bounds("starts_on", span.starts_on, assessor.clock.year.previous.start, latest)
    _check_bounds("ends_on", span.ends_on, span.starts_on, latest)
    return LeaveCase(employee_id, found(leave_type), span, has_document, request_id)


def _check_halves(span: LeaveSpan, leave_type: LeaveType) -> None:
    halves = {"starts_midday": span.starts_midday, "ends_midday": span.ends_midday}
    details = [
        field_detail(name, FieldErrorCode.INVALID_CHOICE)
        for name, is_half in halves.items()
        if is_half and not leave_type.allows_half_days
    ]
    if not details and all(halves.values()) and span.starts_on == span.ends_on:
        # Nothing of the day would be left.
        details.append(field_detail("ends_midday", FieldErrorCode.INVALID_CHOICE))
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)


def _check_bounds(name: str, on: date, first: date, last: date) -> None:
    if not first <= on <= last:
        bounds = {"min": first.isoformat(), "max": last.isoformat()}
        detail = field_detail(name, FieldErrorCode.OUT_OF_RANGE, bounds)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
