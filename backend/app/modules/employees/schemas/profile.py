"""The schema of one's own profile: what HR keeps about the signed-in person (D-101)."""

from app.modules.employees.schemas.background import (
    CertificationRead,
    ExperienceRead,
    QualificationRead,
)
from app.modules.employees.schemas.bank_accounts import BankAccountRead
from app.modules.employees.schemas.contracts import ContractRead
from app.modules.employees.schemas.employees import EmployeeRead
from app.modules.employees.schemas.personal import EmergencyContactRead, PersonalDetailsRead
from app.modules.employees.schemas.skills import EmployeeSkillRead
from app.shared.schemas.base import ResponseSchema


class OwnProfileRead(ResponseSchema):
    """Their national ID and account numbers are shown the way HR's lists show them."""

    employee: EmployeeRead
    personal_details: PersonalDetailsRead
    emergency_contacts: list[EmergencyContactRead]
    contracts: list[ContractRead]
    bank_accounts: list[BankAccountRead]
    qualifications: list[QualificationRead]
    certifications: list[CertificationRead]
    experiences: list[ExperienceRead]
    skills: list[EmployeeSkillRead]
