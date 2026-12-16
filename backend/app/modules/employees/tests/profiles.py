"""Synthetic HR profiles: employment types, contracts, personal details, and emergency contacts
(D-100). No real personal data: the numbers are made up, and don't follow any country's format."""

import uuid
from dataclasses import asdict, dataclass, field
from datetime import date
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import EmergencyContact, EmploymentContract, EmploymentType
from app.modules.employees.tests.factories import JOINED_ON, StaffFactories, StaffRecords
from tests.support.factories import Factory

NATIONAL_ID: Final = "SYN0001234"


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


@dataclass(frozen=True)
class ProfileRecords(StaffRecords):
    """Besides the employee, who has nothing but their record: a colleague with a contract, whose
    type is the organization's only one, and an emergency contact."""

    colleague_id: uuid.UUID
    employment_type_id: uuid.UUID
    contract_id: uuid.UUID
    contact_id: uuid.UUID


@dataclass
class ProfileFactories(StaffFactories):
    types: EmploymentTypeFactory = field(default_factory=EmploymentTypeFactory)
    contracts: ContractFactory = field(default_factory=ContractFactory)
    contacts: EmergencyContactFactory = field(default_factory=EmergencyContactFactory)

    async def organization_with_profiles(self, session: AsyncSession) -> ProfileRecords:
        staff = await self.organization_with_staff(session)
        colleague = await self.employees.placed_in(session, staff)
        employment_type = await self.types.create(session, organization_id=staff.organization_id)
        owner = {"organization_id": staff.organization_id, "employee_id": colleague.id}
        contract = await self.contracts.create(
            session, employment_type_id=employment_type.id, **owner
        )
        contact = await self.contacts.create(session, **owner)
        records = ProfileRecords(
            **asdict(staff),
            colleague_id=colleague.id,
            employment_type_id=employment_type.id,
            contract_id=contract.id,
            contact_id=contact.id,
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


def _json(value: Any) -> Any:
    return str(value) if isinstance(value, uuid.UUID | date) else value
