"""The module's tables (DATABASE_SCHEMA §3, §15)."""

from app.modules.employees.models.background import (
    Certification,
    EmployeeSkill,
    Experience,
    Qualification,
    Skill,
)
from app.modules.employees.models.bank_accounts import BankAccount
from app.modules.employees.models.contracts import EmploymentContract, EmploymentType
from app.modules.employees.models.employees import Employee
from app.modules.employees.models.personal import EmergencyContact, PersonalDetails

__all__ = [
    "BankAccount",
    "Certification",
    "EmergencyContact",
    "Employee",
    "EmployeeSkill",
    "EmploymentContract",
    "EmploymentType",
    "Experience",
    "PersonalDetails",
    "Qualification",
    "Skill",
]
