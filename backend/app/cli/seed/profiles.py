"""Synthetic HR profiles: employment types, and each person's first contract, personal details, and
emergency contact (D-100). Whoever has some already, or has left, is left alone."""

import uuid
from datetime import date
from functools import partial
from typing import Any

from sqlalchemy import select

from app.cli.seed.data import EMAIL_DOMAIN, EMPLOYMENT_TYPES, JOINED_ON, PEOPLE, Person
from app.cli.seed.seeding import Seeding
from app.modules.employees.enums import EmployeeStatus, Gender, MaritalStatus, Relationship
from app.modules.employees.models import (
    EmergencyContact,
    Employee,
    EmploymentContract,
    EmploymentType,
    PersonalDetails,
)
from app.modules.employees.permissions import (
    CONTRACTS_MANAGE,
    EMPLOYMENT_TYPES_MANAGE,
    PERSONAL_DETAILS_MANAGE,
)
from app.modules.employees.schemas.contracts import ContractCreate
from app.modules.employees.schemas.employment_types import EmploymentTypeCreate
from app.modules.employees.schemas.personal import EmergencyContactCreate, PersonalDetailsUpdate
from app.modules.employees.services.contracts import ContractService
from app.modules.employees.services.emergency_contacts import EmergencyContactService
from app.modules.employees.services.employment_types import EmploymentTypeService
from app.modules.employees.services.personal import PersonalDetailsService
from app.shared.services.encryption import secret_box_for


async def seed_profiles(seeding: Seeding) -> None:
    types = EmploymentTypeService(seeding.session, seeding.access(EMPLOYMENT_TYPES_MANAGE))
    for code, name_en, name_ar, requires_end_date in EMPLOYMENT_TYPES:
        payload = EmploymentTypeCreate(
            code=code, name_en=name_en, name_ar=name_ar, requires_end_date=requires_end_date
        )
        create = partial(types.create, payload)
        await seeding.ensure("employment types", code, EmploymentType, create)
    statement = select(Employee.id).where(
        Employee.organization_id == seeding.organization_id,
        Employee.status != EmployeeStatus.LEFT,
    )
    employed = set((await seeding.session.execute(statement)).scalars())
    for number, person in enumerate(PEOPLE, start=1):
        employee_id = seeding.ids[person.code]
        if employee_id in employed:
            await _contract(seeding, person, employee_id)
            await _personal_details(seeding, person, number, employee_id)
            await _emergency_contact(seeding, number, employee_id)


async def _has(seeding: Seeding, model: Any, employee_id: uuid.UUID) -> bool:
    statement = select(model.employee_id).where(model.employee_id == employee_id).limit(1)
    return (await seeding.session.execute(statement)).scalar_one_or_none() is not None


async def _contract(seeding: Seeding, person: Person, employee_id: uuid.UUID) -> None:
    if await _has(seeding, EmploymentContract, employee_id):
        return
    terms = dict(person.contract)
    payload = ContractCreate(
        employment_type_id=seeding.ids[terms.pop("employment_type")],
        reference=f"{person.code}-C1",
        starts_on=JOINED_ON,
        **terms,
    )
    service = ContractService(seeding.session, seeding.access(CONTRACTS_MANAGE))
    await service.create(employee_id, payload)
    seeding.created["contracts"] += 1


async def _personal_details(
    seeding: Seeding, person: Person, number: int, employee_id: uuid.UUID
) -> None:
    if await _has(seeding, PersonalDetails, employee_id):
        return
    settings = seeding.runtime.settings
    details: dict[str, Any] = {
        "date_of_birth": date(1980 + number, number, 10),
        "gender": Gender.FEMALE if number % 2 else Gender.MALE,
        "marital_status": MaritalStatus.MARRIED if number % 3 else MaritalStatus.SINGLE,
        "nationality_code": "EG",
        "personal_email": f"{person.email}.personal@{EMAIL_DOMAIN}",
        "personal_phone": _phone(number),
        "home_address": f"{number} Synthetic Street",
    }
    if settings.encryption_keys:  # Without a key, only this process could open it again.
        details["national_id"] = f"SYN{number:07d}"
    service = PersonalDetailsService(
        seeding.session, seeding.access(PERSONAL_DETAILS_MANAGE), secret_box_for(settings)
    )
    await service.update(employee_id, PersonalDetailsUpdate(version=0, **details))
    seeding.created["personal details"] += 1


async def _emergency_contact(seeding: Seeding, number: int, employee_id: uuid.UUID) -> None:
    if await _has(seeding, EmergencyContact, employee_id):
        return
    payload = EmergencyContactCreate(
        name=f"Synthetic Contact {number}",
        relationship=Relationship.SPOUSE if number % 3 else Relationship.PARENT,
        phone=_phone(100 + number),
    )
    service = EmergencyContactService(seeding.session, seeding.access(PERSONAL_DETAILS_MANAGE))
    await service.create(employee_id, payload)
    seeding.created["emergency contacts"] += 1


def _phone(number: int) -> str:
    """Nobody's: no area or operator has the code 000."""
    return f"+20 000 000 {number:04d}"
