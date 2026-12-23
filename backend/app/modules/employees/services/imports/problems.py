"""What is wrong with a file of employees, beyond what any file may have (D-112, D-132)."""

from enum import StrEnum


class ImportProblem(StrEnum):
    """Beside the shared ones (`imports.*`), the field codes (API_CONVENTIONS §7), and the module's
    own error codes."""

    # Of the whole file, in words that say it holds employees.
    TOO_LARGE = "employees.import.too_large"
    NO_EMPLOYEES = "employees.import.no_employees"
    TOO_MANY_EMPLOYEES = "employees.import.too_many_employees"
    # Of a row.
    REPEATED_CODE = "employees.import.repeated_code"
    NO_NAME = "employees.import.no_name"
