"""A range of days, both included: `start_date` and `end_date` in a query, or in a body
(API_CONVENTIONS §10)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Annotated

from fastapi import Query

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.shared.schemas.fields import Day


@dataclass(frozen=True, slots=True)
class Period:
    """From one day to another, both included."""

    start: date
    end: date


def checked_period(start_date: date, end_date: date, max_days: int) -> Period:
    """`422` on `end_date` unless it is in order and not too long."""
    latest = start_date + timedelta(days=max_days - 1)
    if not start_date <= end_date <= latest:
        bounds = {"min": start_date.isoformat(), "max": latest.isoformat()}
        detail = field_detail("end_date", FieldErrorCode.OUT_OF_RANGE, bounds)
        raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])
    return Period(start_date, end_date)


def period_of(max_days: int) -> Callable[[date, date], Period]:
    """The dependency of a route that takes one: `Annotated[Period, Depends(period_of(92))]`."""

    def period(
        start_date: Annotated[Day, Query(description="The first day")],
        end_date: Annotated[Day, Query(description=f"The last day, at most {max_days} in all")],
    ) -> Period:
        return checked_period(start_date, end_date, max_days)

    return period
