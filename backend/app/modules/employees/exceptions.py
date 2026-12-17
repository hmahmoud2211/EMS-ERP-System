"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError, ErrorDetail


class EmployeesError(StrEnum):
    REPORTING_CYCLE = "employees.reporting_cycle"
    PLACEMENT_MISMATCH = "employees.placement_mismatch"
    PLACEMENT_INACTIVE = "employees.placement_inactive"
    HAS_DIRECT_REPORTS = "employees.has_direct_reports"
    HAS_LATER_CONTRACT = "employees.has_later_contract"
    CONTRACT_OVERLAP = "employees.contract_overlap"
    CONTRACT_OUTLASTS_EMPLOYMENT = "employees.contract_outlasts_employment"
    NATIONAL_ID_UNREADABLE = "employees.national_id_unreadable"
    BANK_ACCOUNT_UNREADABLE = "employees.bank_account_unreadable"
    PRIMARY_BANK_ACCOUNT = "employees.primary_bank_account"
    LIST_FULL = "employees.list_full"
    IMPORT_HAS_PROBLEMS = "employees.import_has_problems"


_STATUS: dict[EmployeesError, int] = {
    EmployeesError.REPORTING_CYCLE: 422,
    EmployeesError.PLACEMENT_MISMATCH: 422,
    EmployeesError.PLACEMENT_INACTIVE: 409,
    EmployeesError.HAS_DIRECT_REPORTS: 409,
    EmployeesError.HAS_LATER_CONTRACT: 409,
    EmployeesError.CONTRACT_OVERLAP: 409,
    EmployeesError.CONTRACT_OUTLASTS_EMPLOYMENT: 409,
    EmployeesError.NATIONAL_ID_UNREADABLE: 409,
    EmployeesError.BANK_ACCOUNT_UNREADABLE: 409,
    EmployeesError.PRIMARY_BANK_ACCOUNT: 409,
    EmployeesError.LIST_FULL: 409,
    EmployeesError.IMPORT_HAS_PROBLEMS: 409,
}


def employees_error(code: EmployeesError, details: list[ErrorDetail] | None = None) -> AppError:
    return AppError(code, status_code=_STATUS[code], details=details)
