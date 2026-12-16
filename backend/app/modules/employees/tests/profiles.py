"""Synthetic HR profiles (D-100, D-101). No real personal data: the national IDs are made up and
follow no country's format, and the IBANs are of banks that don't exist."""

import uuid
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.employees.models import (
    BankAccount,
    Certification,
    EmergencyContact,
    EmployeeSkill,
    EmploymentContract,
    EmploymentType,
    Experience,
    Qualification,
    Skill,
)
from app.modules.employees.services.sealed import ACCOUNT_NUMBER
from app.modules.employees.tests.factories import JOINED_ON, StaffFactories, StaffRecords
from app.shared.services.encryption import secret_box_for
from tests.support.factories import Factory

NATIONAL_ID: Final = "SYN0001234"


def iban(country: str, account: str) -> str:
    """With the check digits that fit (ISO 13616)."""
    digits = "".join(str(int(character, 36)) for character in f"{account}{country}00")
    return f"{country}{98 - int(digits) % 97:02d}{account}"


# No bank has the code 0000.
IBAN: Final = iban("EG", "0000" + "0000" + "00000000012345678")
OTHER_IBAN: Final = iban("EG", "0000" + "0000" + "00000000087654321")


class EmploymentTypeFactory(Factory[EmploymentType]):
    """Pass `organization_id`. Open-ended unless `requires_end_date`."""

    model = EmploymentType

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"SYN-T{sequence:03d}",
            "name_en": f"Synthetic type {sequence}",
            "name_ar": f"نوع تجريبي {sequence}",
        }


class ContractFactory(Factory[EmploymentContract]):
    """Pass `organization_id`, `employee_id`, and `employment_type_id`."""

    model = EmploymentContract

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {"reference": f"SYN-C{sequence:04d}", "starts_on": JOINED_ON}


class EmergencyContactFactory(Factory[EmergencyContact]):
    """Pass `organization_id` and `employee_id`."""

    model = EmergencyContact

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "name": f"Synthetic Contact {sequence}",
            "relationship": "sibling",
            "phone": "+20 100 000 0002",
        }


class QualificationFactory(Factory[Qualification]):
    """Pass `organization_id` and `employee_id`, like the rest of what belongs to an employee."""

    model = Qualification

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {"level": "bachelor", "title": f"Synthetic degree {sequence}"}


class CertificationFactory(Factory[Certification]):
    model = Certification

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {"name": f"Synthetic certificate {sequence}"}


class ExperienceFactory(Factory[Experience]):
    model = Experience

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "employer": f"Synthetic Company {sequence}",
            "job_title": "Synthetic engineer",
            "starts_on": date(2020, 1, 1),
        }


class SkillFactory(Factory[Skill]):
    """One of the organization's list. Pass `organization_id`."""

    model = Skill

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {
            "code": f"SYN-S{sequence:03d}",
            "kind": "specialization",
            "name_en": f"Synthetic field {sequence}",
            "name_ar": f"تخصص تجريبي {sequence}",
        }


class EmployeeSkillFactory(Factory[EmployeeSkill]):
    """Pass `skill_id` too."""

    model = EmployeeSkill

    def defaults(self, sequence: int) -> dict[str, Any]:
        return {"level": "basic"}


class BankAccountFactory(Factory[BankAccount]):
    """A primary account with the number `IBAN`."""

    model = BankAccount

    def defaults(self, sequence: int) -> dict[str, Any]:
        account_id = uuid.uuid7()
        return {
            "id": account_id,
            "bank_name": f"Synthetic Bank {sequence}",
            "holder_name": "Synthetic Holder",
            "number_type": "iban",
            "number_sealed": ACCOUNT_NUMBER.seal(secret_box_for(get_settings()), account_id, IBAN),
            "number_ending": IBAN[-4:],
            "is_primary": True,
        }


@dataclass(frozen=True)
class ProfileRecords(StaffRecords):
    """Besides the employee, who has nothing but their record: a colleague who has one of
    everything. The type of the contract, and the skill, are the organization's only ones."""

    colleague_id: uuid.UUID
    employment_type_id: uuid.UUID
    contract_id: uuid.UUID
    contact_id: uuid.UUID
    qualification_id: uuid.UUID
    certification_id: uuid.UUID
    experience_id: uuid.UUID
    skill_id: uuid.UUID
    employee_skill_id: uuid.UUID
    bank_account_id: uuid.UUID


@dataclass
class ProfileFactories(StaffFactories):
    types: EmploymentTypeFactory = field(default_factory=EmploymentTypeFactory)
    contracts: ContractFactory = field(default_factory=ContractFactory)
    contacts: EmergencyContactFactory = field(default_factory=EmergencyContactFactory)
    qualifications: QualificationFactory = field(default_factory=QualificationFactory)
    certifications: CertificationFactory = field(default_factory=CertificationFactory)
    experiences: ExperienceFactory = field(default_factory=ExperienceFactory)
    skills: SkillFactory = field(default_factory=SkillFactory)
    employee_skills: EmployeeSkillFactory = field(default_factory=EmployeeSkillFactory)
    bank_accounts: BankAccountFactory = field(default_factory=BankAccountFactory)

    async def organization_with_profiles(self, session: AsyncSession) -> ProfileRecords:
        staff = await self.organization_with_staff(session)
        colleague = await self.employees.placed_in(session, staff)
        employment_type = await self.types.create(session, organization_id=staff.organization_id)
        owner = {"organization_id": staff.organization_id, "employee_id": colleague.id}
        contract = await self.contracts.create(
            session, employment_type_id=employment_type.id, **owner
        )
        skill = await self.skills.create(session, organization_id=staff.organization_id)
        records = ProfileRecords(
            **asdict(staff),
            colleague_id=colleague.id,
            employment_type_id=employment_type.id,
            contract_id=contract.id,
            contact_id=(await self.contacts.create(session, **owner)).id,
            qualification_id=(await self.qualifications.create(session, **owner)).id,
            certification_id=(await self.certifications.create(session, **owner)).id,
            experience_id=(await self.experiences.create(session, **owner)).id,
            skill_id=skill.id,
            employee_skill_id=(
                await self.employee_skills.create(session, skill_id=skill.id, **owner)
            ).id,
            bank_account_id=(await self.bank_accounts.create(session, **owner)).id,
        )
        await session.commit()
        return records


def terms(records: ProfileRecords, **changes: Any) -> dict[str, Any]:
    """A contract's request body: open-ended, from the joining date."""
    body = {
        "employment_type_id": records.employment_type_id,
        "starts_on": JOINED_ON,
        "reference": "SYN-C-NEW",
        "notice_days": 30,
    }
    return {name: _json(value) for name, value in (body | changes).items()}


PERSONAL: Final[dict[str, Any]] = {
    "national_id": NATIONAL_ID,
    "date_of_birth": "1990-02-03",
    "gender": "female",
    "marital_status": "single",
    "nationality_code": "EG",
    "personal_email": "synthetic.person@example.com",
    "personal_phone": "+20 100 000 0003",
    "home_address": "1 Synthetic Street",
}
CONTACT: Final[dict[str, Any]] = {
    "name": "Synthetic Parent",
    "relationship": "parent",
    "phone": "+20 100 000 0004",
}
QUALIFICATION: Final[dict[str, Any]] = {
    "level": "master",
    "title": "MSc in Synthetic Engineering",
    "institution": "Synthetic University",
    "completed_year": 2018,
}
CERTIFICATION: Final[dict[str, Any]] = {
    "name": "Synthetic Safety Certificate",
    "issuer": "Synthetic Board",
    "credential_number": "SYN-777",
    "issued_on": "2025-03-01",
    "expires_on": "2028-02-29",
    "remind_days_before": 60,
}
EXPERIENCE: Final[dict[str, Any]] = {
    "employer": "Synthetic Controls Co.",
    "job_title": "Automation engineer",
    "starts_on": "2016-05-01",
    "ends_on": "2019-12-31",
    "summary": "Commissioned synthetic pump stations.",
}
BANK_ACCOUNT: Final[dict[str, Any]] = {
    "bank_name": "Synthetic Savings Bank",
    "holder_name": "Synthetic Person",
    "number_type": "iban",
    "number": IBAN,
    "swift_code": "SYNTEGC0",
    "currency_code": "EGP",
}


def _json(value: Any) -> Any:
    return str(value) if isinstance(value, uuid.UUID | date) else value
