"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class EmployeesError(StrEnum):
    REPORTING_CYCLE = "employees.reporting_cycle"
    PLACEMENT_MISMATCH = "employees.placement_mismatch"
    PLACEMENT_INACTIVE = "employees.placement_inactive"
    HAS_DIRECT_REPORTS = "employees.has_direct_reports"


_STATUS: dict[EmployeesError, int] = {
    EmployeesError.REPORTING_CYCLE: 422,
    EmployeesError.PLACEMENT_MISMATCH: 422,
    EmployeesError.PLACEMENT_INACTIVE: 409,
    EmployeesError.HAS_DIRECT_REPORTS: 409,
}


def employees_error(code: EmployeesError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
