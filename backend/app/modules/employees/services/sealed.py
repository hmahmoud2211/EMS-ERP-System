"""The employees module's sealed numbers (`app.shared.services.sealed`, D-100, D-101)."""

from typing import Final

from app.modules.employees.exceptions import EmployeesError
from app.shared.services.sealed import SealedNumber

NATIONAL_ID: Final = SealedNumber(
    "employee_personal_details.national_id", EmployeesError.NATIONAL_ID_UNREADABLE
)
ACCOUNT_NUMBER: Final = SealedNumber(
    "employee_bank_accounts.number", EmployeesError.BANK_ACCOUNT_UNREADABLE
)
