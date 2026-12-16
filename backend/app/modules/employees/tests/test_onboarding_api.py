"""Onboarding (Workflow D, D1; D-100): the whole profile in one request, or none of it."""

import uuid
from datetime import date
from typing import Any

import httpx
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.events import EMPLOYEE_ONBOARDED
from app.modules.employees.models import (
    EmergencyContact,
    Employee,
    EmploymentContract,
    PersonalDetails,
)
from app.modules.employees.permissions import CONTRACTS_MANAGE, CREATE, PERSONAL_DETAILS_MANAGE
from app.modules.employees.tests.endpoints import (
    CONTACTS,
    CONTRACTS,
    EMPLOYEES,
    ONBOARDINGS,
    new_hire,
    onboarding,
)
from app.modules.employees.tests.profiles import (
    CONTACT,
    NATIONAL_ID,
    PERSONAL,
    ProfileRecords,
    terms,
)
from app.shared.models.outbox import OutboxEvent
from app.shared.services.scope import DataScope
from tests.support.access import Caller, GrantTable, caller_with
from tests.support.api import error_code, field_errors
from tests.support.events import latest_event

PARTS = (Employee, EmploymentContract, PersonalDetails, EmergencyContact)


async def _onboard(client: httpx.AsyncClient, caller: Caller, body: Any) -> httpx.Response:
    return await client.post(ONBOARDINGS, headers=caller.headers, json=body)


async def _counts(session: AsyncSession) -> list[int]:
    """How many records of each part there are, and how many events."""
    tables = (*PARTS, OutboxEvent)
    counted = [await session.scalar(select(func.count()).select_from(model)) for model in tables]
    return [count or 0 for count in counted]


async def test_adds_the_whole_profile(
    client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords, db_session: AsyncSession
) -> None:
    added = await _onboard(client, hr, onboarding(profile_a))
    assert added.status_code == 201, added.text
    employee = added.json()
    assert (employee["employee_code"], employee["status"]) == ("SYN-NEW", "active")
    assert added.headers["Location"] == f"{EMPLOYEES}/{employee['id']}"
    assert NATIONAL_ID not in added.text

    async def read(url: str) -> Any:
        return (await client.get(url, headers=hr.headers)).json()

    assert await read(added.headers["Location"]) == employee
    ((contract),) = (await read(CONTRACTS.format(parent=employee["id"])))["items"]
    assert (contract["starts_on"], contract["notice_days"]) == (employee["joined_on"], 30)
    details = await read(f"{EMPLOYEES}/{employee['id']}/personal-details")
    assert (details["home_address"], details["version"]) == (PERSONAL["home_address"], 1)
    number = await read(f"{EMPLOYEES}/{employee['id']}/national-id")
    assert number == {"national_id": NATIONAL_ID}
    ((contact),) = (await read(CONTACTS.format(parent=employee["id"])))["items"]
    assert contact["name"] == CONTACT["name"]

    event = await latest_event(db_session, EMPLOYEE_ONBOARDED)
    assert event.organization_id == profile_a.organization_id
    assert event.payload.model_dump(mode="json") == {"employee_id": employee["id"]}


async def test_only_the_record_and_the_contract_are_needed(
    client: httpx.AsyncClient,
    grants: GrantTable,
    profile_a: ProfileRecords,
    db_session: AsyncSession,
) -> None:
    """So it works without the permission for personal details, and the contract may start later."""
    caller = caller_with(grants, profile_a.organization_id, CREATE, CONTRACTS_MANAGE)
    contract = terms(profile_a, starts_on="2026-04-01", probation_ends_on="2026-06-30")
    body = {"employee": new_hire(profile_a), "contract": contract}
    added = await _onboard(client, caller, body)
    assert added.status_code == 201, added.text
    starts = select(EmploymentContract.starts_on).where(
        EmploymentContract.employee_id == uuid.UUID(added.json()["id"])
    )
    assert (await db_session.execute(starts)).scalar_one() == date(2026, 4, 1)

    without_contract = await _onboard(client, caller, {"employee": new_hire(profile_a)})
    assert field_errors(without_contract) == {("contract", "required")}


@pytest.mark.parametrize("missing", [CREATE, CONTRACTS_MANAGE, PERSONAL_DETAILS_MANAGE])
@pytest.mark.parametrize("part", ["personal_details", "emergency_contacts"])
async def test_it_needs_the_permission_of_every_step(
    client: httpx.AsyncClient,
    grants: GrantTable,
    profile_a: ProfileRecords,
    db_session: AsyncSession,
    missing: str,
    part: str,
) -> None:
    needed = {CREATE, CONTRACTS_MANAGE, PERSONAL_DETAILS_MANAGE} - {missing}
    caller = caller_with(grants, profile_a.organization_id, *needed)
    body = onboarding(profile_a)
    del body[{"personal_details": "emergency_contacts"}.get(part, "personal_details")]
    before = await _counts(db_session)
    assert error_code(await _onboard(client, caller, body)) == (403, "permission_denied")
    assert await _counts(db_session) == before


async def test_a_narrow_grant_for_a_step_is_not_enough(
    client: httpx.AsyncClient, grants: GrantTable, profile_a: ProfileRecords
) -> None:
    caller = caller_with(grants, profile_a.organization_id, CREATE, PERSONAL_DETAILS_MANAGE)
    grants.grant(
        caller.user_id, caller.organization_id, CONTRACTS_MANAGE, scope=DataScope.DEPARTMENT
    )
    refused = await _onboard(client, caller, onboarding(profile_a))
    assert error_code(refused) == (403, "permission_denied")


def _changed(records: ProfileRecords, part: str, **changes: Any) -> dict[str, Any]:
    body = onboarding(records)
    return body | {part: body[part] | changes}


@pytest.mark.parametrize(
    ("part", "changes", "field", "code"),
    [
        ("employee", {"branch_id": str(uuid.uuid7())}, "branch_id", "invalid_reference"),
        ("contract", {"ends_on": "2026-02-28"}, "ends_on", "out_of_range"),
        (
            "contract",
            {"employment_type_id": str(uuid.uuid7())},
            "employment_type_id",
            "invalid_reference",
        ),
        ("personal_details", {"date_of_birth": "1800-01-01"}, "date_of_birth", "out_of_range"),
        ("personal_details", {"nationality_code": "ZZ"}, "nationality_code", "invalid_reference"),
        ("personal_details", {"national_id": "12"}, "national_id", "invalid_format"),
    ],
)
async def test_a_mistake_names_its_part_and_saves_nothing(
    client: httpx.AsyncClient,
    hr: Caller,
    profile_a: ProfileRecords,
    db_session: AsyncSession,
    part: str,
    changes: dict[str, Any],
    field: str,
    code: str,
) -> None:
    before = await _counts(db_session)
    refused = await _onboard(client, hr, _changed(profile_a, part, **changes))
    assert error_code(refused) == (422, "validation_error")
    assert field_errors(refused) == {(f"{part}.{field}", code)}
    await db_session.rollback()
    assert await _counts(db_session) == before


async def test_a_code_in_use_names_the_employees_part(
    client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords
) -> None:
    assert (await _onboard(client, hr, onboarding(profile_a))).status_code == 201
    again = await _onboard(client, hr, onboarding(profile_a))
    assert error_code(again) == (409, "duplicate_record")
    assert field_errors(again) == {("employee.employee_code", "not_unique")}


async def test_at_most_five_contacts_fit(
    client: httpx.AsyncClient, hr: Caller, profile_a: ProfileRecords
) -> None:
    contacts = [CONTACT] * 6
    refused = await _onboard(client, hr, onboarding(profile_a, emergency_contacts=contacts))
    assert {field for field, _ in field_errors(refused)} == {"emergency_contacts"}
    added = await _onboard(client, hr, onboarding(profile_a, emergency_contacts=contacts[:5]))
    assert added.status_code == 201, added.text
