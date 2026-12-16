"""Everyone's own profile (PERMISSIONS §6.2, D-101): what HR keeps about them, to read. They change
their own contact details and emergency contacts with the same services HR uses."""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import (
    BankAccount,
    Certification,
    EmergencyContact,
    Employee,
    EmployeeSkill,
    EmploymentContract,
    Experience,
    PersonalDetails,
    Qualification,
)
from app.modules.employees.services.background import (
    CertificationService,
    EmployeeSkillService,
    ExperienceService,
    QualificationService,
)
from app.modules.employees.services.bank_accounts import BankAccountService
from app.modules.employees.services.contracts import ContractService
from app.modules.employees.services.emergency_contacts import EmergencyContactService
from app.modules.employees.services.employees import EmployeeService
from app.modules.employees.services.own import OwnRecord
from app.modules.employees.services.personal import PersonalDetailsService
from app.shared.services.encryption import SecretBox


@dataclass(frozen=True)
class OwnProfile:
    employee: Employee
    personal_details: PersonalDetails
    emergency_contacts: list[EmergencyContact]
    contracts: list[EmploymentContract]
    bank_accounts: list[BankAccount]
    qualifications: list[Qualification]
    certifications: list[Certification]
    experiences: list[Experience]
    skills: list[EmployeeSkill]


async def own_profile(session: AsyncSession, own: OwnRecord, box: SecretBox) -> OwnProfile:
    mine = own.employee_id
    return OwnProfile(
        employee=await EmployeeService(session, own).get(mine),
        personal_details=await PersonalDetailsService(session, own, box).details(mine),
        emergency_contacts=await EmergencyContactService(session, own).of(mine),
        contracts=await ContractService(session, own).of(mine),
        bank_accounts=await BankAccountService(session, own, box).of(mine),
        qualifications=await QualificationService(session, own).of(mine),
        certifications=await CertificationService(session, own).of(mine),
        experiences=await ExperienceService(session, own).of(mine),
        skills=await EmployeeSkillService(session, own).of(mine),
    )
