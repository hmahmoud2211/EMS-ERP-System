"""Which of a policy's rules go together (D-107)."""

from collections.abc import Mapping
from typing import Any, Final

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.leave.models import LeaveType

# What gives days, and what becomes of them.
_OF_A_BALANCE: Final = (
    "accrual",
    "steps",
    "carryover_max_days",
    "carryover_expires_after_months",
)


def check_shape(leave_type: LeaveType, values: Mapping[str, Any]) -> None:
    """`422` unless a type with a balance gets days, and one without gets none."""
    details = _balance_rules(values) if leave_type.has_balance else _no_balance_rules(values)
    if values["notice_days"] and values["backdated_days"]:
        details.append(field_detail("backdated_days", FieldErrorCode.OUT_OF_RANGE, {"max": 0}))
    if details:
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)


def _no_balance_rules(values: Mapping[str, Any]) -> list[ErrorDetail]:
    return [
        field_detail(name, FieldErrorCode.INVALID_CHOICE) for name in _OF_A_BALANCE if values[name]
    ]


def _balance_rules(values: Mapping[str, Any]) -> list[ErrorDetail]:
    """Its steps begin with the first day of service, and follow each other."""
    details = []
    if values["accrual"] is None:
        details.append(field_detail("accrual", FieldErrorCode.REQUIRED))
    months = [step["after_months"] for step in values["steps"]]
    if not months:
        details.append(field_detail("steps", FieldErrorCode.REQUIRED))
    for index, after in enumerate(months):
        name = f"steps.{index}.after_months"
        if index == 0 and after != 0:
            details.append(field_detail(name, FieldErrorCode.OUT_OF_RANGE, {"max": 0}))
        elif index > 0 and after <= months[index - 1]:
            bounds = {"min": months[index - 1] + 1}
            details.append(field_detail(name, FieldErrorCode.OUT_OF_RANGE, bounds))
    return details
