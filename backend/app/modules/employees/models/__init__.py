"""The module's tables (DATABASE_SCHEMA §3, §15)."""

from app.modules.employees.models.contracts import EmploymentContract, EmploymentType
from app.modules.employees.models.employees import Employee
from app.modules.employees.models.personal import EmergencyContact, PersonalDetails

__all__ = [
    "EmergencyContact",
    "Employee",
    "EmploymentContract",
    "EmploymentType",
    "PersonalDetails",
]
