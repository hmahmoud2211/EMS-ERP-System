"""What the database guarantees about contracts, types, and what else belongs to an employee, even
if a service check is missed (DATABASE_SCHEMA §15)."""

import uuid
from datetime import date
from typing import Any

import pytest
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Employee, PersonalDetails
from app.modules.employees.tests.profiles import ProfileFactories, ProfileRecords
from tests.support.access import ensure_test_user
from tests.support.constraints import insert, violated_constraint
from tests.support.files import stored_file

YEAR = {"starts_on": date(2025, 1, 1), "ends_on": date(2025, 12, 31)}


def _contract(records: ProfileRecords, **values: Any) -> dict[str, Any]:
    return {
        "organization_id": records.organization_id,
        "employee_id": records.colleague_id,
        "employment_type_id": records.employment_type_id,
    } | values


@pytest.mark.parametrize(
    "days",
    [
        {"starts_on": date(2026, 1, 4)},
        {"starts_on": date(2025, 1, 1)},
        {"starts_on": date(2025, 1, 1), "ends_on": date(2026, 1, 4)},
        {"starts_on": date(2030, 1, 1), "ends_on": date(2030, 1, 1)},
        {"starts_on": date(2025, 1, 1), "ended_on": date(2026, 1, 4)},
    ],
)
async def test_contracts_never_overlap(
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
    days: dict[str, date],
) -> None:
    record = factories.contracts.build(**_contract(profile_a, **days))
    assert await violated_constraint(db_session, record) == "ex_employment_contracts_no_overlap"


async def test_contracts_may_follow_each_other_to_the_day(
    db_session: AsyncSession, factories: ProfileFactories, profile_a: ProfileRecords
) -> None:
    ended_early = {"starts_on": date(2025, 1, 1), "ends_on": date(2030, 1, 1)}
    first = _contract(profile_a, ended_on=date(2025, 6, 30), **ended_early)
    await insert(db_session, factories.contracts.build(**first))
    second = {"starts_on": date(2025, 7, 1), "ends_on": date(2026, 1, 3)}
    await insert(db_session, factories.contracts.build(**_contract(profile_a, **second)))


CONTRACT_CHECKS: dict[str, dict[str, Any]] = {
    "ck_employment_contracts_ends_after_start": {"ends_on": date(2024, 12, 31)},
    "ck_employment_contracts_ended_after_start": {"ended_on": date(2024, 12, 31)},
    "ck_employment_contracts_ended_by_agreed_end": {"ended_on": date(2026, 1, 1)},
    "ck_employment_contracts_probation_after_start": {"probation_ends_on": date(2024, 12, 31)},
    "ck_employment_contracts_probation_by_agreed_end": {"probation_ends_on": date(2026, 1, 1)},
    "ck_employment_contracts_notice_days_range": {"notice_days": 366},
    "ck_employment_contracts_remind_days_before_range": {"remind_days_before": 366},
}


@pytest.mark.parametrize("constraint", CONTRACT_CHECKS)
async def test_checks_back_the_contract_rules(
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
    constraint: str,
) -> None:
    # A range that ends before it starts is an error of its own, before any check: no overlap
    # decides that one, so the employee here has no other contract.
    values = _contract(profile_a, **(YEAR | CONTRACT_CHECKS[constraint]))
    record = factories.contracts.build(**values | {"employee_id": profile_a.employee_id})
    assert await violated_constraint(db_session, record) == constraint


async def test_the_links_stay_in_the_organization(
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
    profile_b: ProfileRecords,
) -> None:
    foreign_type = _contract(profile_a, employment_type_id=profile_b.employment_type_id, **YEAR)
    of_employee = {
        "organization_id": profile_a.organization_id,
        "employee_id": profile_b.employee_id,
    }
    cases = {
        "fk_employment_contracts_organization_id_employment_type_id_employment_types": (
            factories.contracts.build(**foreign_type)
        ),
        "fk_emergency_contacts_organization_id_employee_id_employees": (
            factories.contacts.build(**of_employee)
        ),
        "fk_employee_personal_details_organization_id_employee_id_employees": (
            PersonalDetails(**of_employee)
        ),
    }
    for constraint, record in cases.items():
        # PostgreSQL cuts a name at 63 bytes, and SQLAlchemy ends a long one with a hash.
        assert (await violated_constraint(db_session, record))[:50] == constraint[:50]


async def test_an_employee_has_one_set_of_details(
    db_session: AsyncSession, profile_a: ProfileRecords
) -> None:
    owner = {"organization_id": profile_a.organization_id, "employee_id": profile_a.employee_id}
    await insert(db_session, PersonalDetails(**owner))
    db_session.expunge_all()
    assert await violated_constraint(db_session, PersonalDetails(**owner)) == (
        "pk_employee_personal_details"
    )


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"gender": "unknown"}, "ck_employee_personal_details_gender"),
        ({"marital_status": "unknown"}, "ck_employee_personal_details_marital_status"),
        ({"nationality_code": "ZZ"}, "fk_employee_personal_details_nationality_code_countries"),
    ],
)
async def test_the_details_come_from_their_lists(
    db_session: AsyncSession, profile_a: ProfileRecords, values: dict[str, str], constraint: str
) -> None:
    owner = {"organization_id": profile_a.organization_id, "employee_id": profile_a.employee_id}
    assert await violated_constraint(db_session, PersonalDetails(**owner, **values)) == constraint


type Case = tuple[str, dict[str, Any]]
# constraint: the factory, and the values that break it.
PART_CHECKS: dict[str, Case] = {
    "ck_employee_qualifications_level": ("qualifications", {"level": "unknown"}),
    "ck_employee_qualifications_completed_year_range": (
        "qualifications",
        {"completed_year": 1949},
    ),
    "ck_employee_certifications_expires_after_issue": (
        "certifications",
        {"issued_on": date(2026, 1, 2), "expires_on": date(2026, 1, 1)},
    ),
    "ck_employee_certifications_remind_days_before_range": (
        "certifications",
        {"remind_days_before": -1},
    ),
    "ck_employee_experiences_ends_after_start": ("experiences", {"ends_on": date(2019, 12, 31)}),
    "ck_employee_experiences_summary_length": ("experiences", {"summary": "x" * 1001}),
    "ck_employee_skills_level": ("employee_skills", {"level": "unknown"}),
    "ck_employee_bank_accounts_number_type": ("bank_accounts", {"number_type": "card"}),
    "fk_employee_bank_accounts_currency_code_currencies": (
        "bank_accounts",
        {"currency_code": "ZZZ"},
    ),
}
# Each kind of what belongs to an employee, and its table.
TABLES = {
    "qualifications": "employee_qualifications",
    "certifications": "employee_certifications",
    "experiences": "employee_experiences",
    "employee_skills": "employee_skills",
    "bank_accounts": "employee_bank_accounts",
}


def _part(factories: ProfileFactories, records: ProfileRecords, kind: str, **values: Any) -> object:
    """Not saved yet: one of the employee's, who has none."""
    owner = {"organization_id": records.organization_id, "employee_id": records.employee_id}
    if kind == "employee_skills":
        owner["skill_id"] = records.skill_id
    part: object = getattr(factories, kind).build(**{**owner, **values})
    return part


@pytest.mark.parametrize("constraint", PART_CHECKS)
async def test_checks_back_the_rules_of_each_part(
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
    constraint: str,
) -> None:
    kind, values = PART_CHECKS[constraint]
    record = _part(factories, profile_a, kind, **values)
    assert await violated_constraint(db_session, record) == constraint


@pytest.mark.parametrize("kind", TABLES)
async def test_every_part_is_of_an_employee_of_its_organization(
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
    profile_b: ProfileRecords,
    kind: str,
) -> None:
    await insert(db_session, _part(factories, profile_a, kind))
    foreign = _part(factories, profile_a, kind, employee_id=profile_b.employee_id)
    violated = await violated_constraint(db_session, foreign)
    # A long name is cut, and ends with a hash.
    expected = f"fk_{TABLES[kind]}_organization_id_employee_id_employees"
    assert violated[:50] == expected[:50]


async def test_an_employees_skill_is_of_their_organizations_list_and_there_once(
    db_session: AsyncSession,
    factories: ProfileFactories,
    profile_a: ProfileRecords,
    profile_b: ProfileRecords,
) -> None:
    foreign = _part(factories, profile_a, "employee_skills", skill_id=profile_b.skill_id)
    violated = await violated_constraint(db_session, foreign)
    assert violated == "fk_employee_skills_organization_id_skill_id_skills"
    await insert(db_session, _part(factories, profile_a, "employee_skills"))
    violated = await violated_constraint(db_session, _part(factories, profile_a, "employee_skills"))
    assert violated == "uq_employee_skills_organization_id_employee_id_skill_id"


async def test_one_bank_account_is_primary(
    db_session: AsyncSession, factories: ProfileFactories, profile_a: ProfileRecords
) -> None:
    await insert(db_session, _part(factories, profile_a, "bank_accounts"))
    others = [_part(factories, profile_a, "bank_accounts", is_primary=False) for _ in range(2)]
    for other in others:
        await insert(db_session, other)
    second = _part(factories, profile_a, "bank_accounts")
    assert await violated_constraint(db_session, second) == "uq_employee_bank_accounts_primary"


async def test_a_photo_is_a_file_of_the_organization_and_of_one_employee(
    db_session: AsyncSession, profile_a: ProfileRecords, profile_b: ProfileRecords
) -> None:
    user_id = uuid.uuid7()
    await ensure_test_user(db_session, user_id)
    owner = (db_session, profile_a.organization_id, user_id)
    taken, free = [await stored_file(*owner, purpose="employees.photo") for _ in range(2)]

    async def give(employee_id: uuid.UUID, photo: uuid.UUID) -> None:
        async with db_session.begin_nested():
            statement = update(Employee).where(Employee.id == employee_id)
            await db_session.execute(statement.values(photo_file_id=photo))

    await give(profile_a.employee_id, taken)
    with pytest.raises(IntegrityError, match="uq_employees_photo_file_id"):
        await give(profile_a.colleague_id, taken)
    with pytest.raises(IntegrityError, match="fk_employees_organization_id_photo_file_id"):
        await give(profile_b.employee_id, free)


async def test_a_skill_has_a_name_a_kind_and_a_code_of_its_own(
    db_session: AsyncSession, factories: ProfileFactories, profile_a: ProfileRecords
) -> None:
    owner = {"organization_id": profile_a.organization_id}
    first = factories.skills.build(**owner, code="SYN-ONE")
    await insert(db_session, first)
    cases: dict[str, dict[str, Any]] = {
        "uq_skills_organization_id_code": {"code": "SYN-ONE"},
        "ck_skills_name_present": {"name_en": None, "name_ar": None},
        "ck_skills_kind": {"kind": "hobby"},
        "ck_skills_status": {"status": "unknown"},
    }
    for constraint, values in cases.items():
        record = factories.skills.build(**owner, **values)
        assert await violated_constraint(db_session, record) == constraint
