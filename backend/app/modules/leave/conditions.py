"""What a policy asks of a leave (D-107), with no database of its own.

Leave that HR enters, and leave at the moment it is approved, only has to fit the employee's
service, their other leave, and their balance. The rest is for whoever asks.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, FieldErrorCode
from app.modules.leave.counting import LeaveSpan
from app.modules.leave.exceptions import LeaveError, leave_error
from app.modules.leave.rules import Rule
from app.modules.leave.years import add_months


@dataclass(frozen=True, slots=True)
class Refusal:
    """Why a leave can't be, and what could: the field to change, and its bound."""

    code: LeaveError
    where: str | None = None
    params: Mapping[str, Any] = field(default_factory=dict)

    def error(self) -> AppError:
        if self.where is None:
            return leave_error(self.code)
        is_missing = self.code is LeaveError.DOCUMENT_REQUIRED
        code = FieldErrorCode.REQUIRED if is_missing else FieldErrorCode.OUT_OF_RANGE
        return leave_error(self.code, [field_detail(self.where, code, dict(self.params))])


def refused_by_dates(
    span: LeaveSpan, rule: Rule | None, joined_on: date, today: date
) -> Refusal | None:
    """Asked for in time, and after the first months of service if the type isn't for those."""
    if rule is None:
        return Refusal(LeaveError.NO_POLICY)
    earliest = today + timedelta(days=rule.notice_days - rule.backdated_days)
    if span.starts_on < earliest:
        code = LeaveError.TOO_SOON if rule.notice_days else LeaveError.TOO_LATE
        return Refusal(code, "starts_on", {"min": earliest.isoformat()})
    available = add_months(joined_on, rule.available_after_months)
    if span.starts_on < available:
        return Refusal(LeaveError.WAITING_PERIOD, "starts_on", {"min": available.isoformat()})
    return None


def refused_by_days(days: Decimal, rule: Rule, *, has_document: bool) -> Refusal | None:
    """Not too long, and with a document if it is long enough to need one."""
    longest = rule.max_days_per_request
    if longest is not None and days > longest:
        return Refusal(LeaveError.TOO_LONG, "ends_on", {"max": format(longest.normalize(), "f")})
    after = rule.document_after_days
    if after is not None and days > after and not has_document:
        return Refusal(LeaveError.DOCUMENT_REQUIRED, "file_ids")
    return None
