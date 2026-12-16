"""The schema for onboarding: a new employee in one request (Workflow D, step D1; D-100)."""

from datetime import date

from pydantic import Field

from app.modules.employees.schemas.contracts import ContractTerms
from app.modules.employees.schemas.employees import EmployeeCreate
from app.modules.employees.schemas.personal import (
    MAX_EMERGENCY_CONTACTS,
    EmergencyContactCreate,
    PersonalDetailsInput,
)
from app.shared.schemas.base import RequestSchema


class FirstContract(ContractTerms):
    starts_on: date | None = Field(default=None, description="`joined_on` unless given")


class OnboardingCreate(RequestSchema):
    employee: EmployeeCreate
    contract: FirstContract
    personal_details: PersonalDetailsInput | None = None
    emergency_contacts: list[EmergencyContactCreate] = Field(
        default_factory=list, max_length=MAX_EMERGENCY_CONTACTS
    )
