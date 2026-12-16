"""What the database guarantees about contracts, types, personal details, and contacts, even if a
service check is missed (DATABASE_SCHEMA §15)."""

from datetime import date
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import PersonalDetails
from app.modules.employees.tests.profiles import ProfileFactories, ProfileRecords
from tests.support.constraints import insert, violated_constraint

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
