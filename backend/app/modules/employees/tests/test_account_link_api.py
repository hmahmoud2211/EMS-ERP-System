"""An employee's sign-in account (D-062): internal accounts only, one employee per organization."""

import uuid

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.interface import EmployeeLogin, login_account
from app.modules.employees.models import Employee
from app.modules.employees.tests.api import edit, set_status
from app.modules.employees.tests.endpoints import EMPLOYEES, new_hire
from app.modules.employees.tests.factories import StaffRecords
from app.modules.users.tests.factories import UserFactory
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


@pytest.fixture
async def account_id(db_session: AsyncSession) -> uuid.UUID:
    user = await UserFactory().create(db_session)
    await db_session.commit()
    return user.id


async def test_links_an_internal_account(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords, account_id: uuid.UUID
) -> None:
    created = await client.post(
        EMPLOYEES, headers=admin.headers, json=new_hire(org_a) | {"user_id": str(account_id)}
    )
    assert created.status_code == 201, created.text
    assert created.json()["user_id"] == str(account_id)
    cleared = await edit(client, admin, created.json()["id"], user_id=None)
    assert cleared.json()["user_id"] is None


async def test_refuses_unknown_and_external_accounts(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    org_a: StaffRecords,
) -> None:
    portal = await UserFactory().create(db_session, user_type="external_customer")
    portal_id = portal.id
    await db_session.commit()
    unknown = await edit(client, admin, org_a.employee_id, user_id=uuid.uuid7())
    assert field_errors(unknown) == {("user_id", "invalid_reference")}
    external = await edit(client, admin, org_a.employee_id, user_id=portal_id)
    assert field_errors(external) == {("user_id", "invalid_choice")}


async def test_one_employee_per_account_in_an_organization(
    client: httpx.AsyncClient,
    admin: Caller,
    admin_b: Caller,
    org_a: StaffRecords,
    org_b: StaffRecords,
    account_id: uuid.UUID,
) -> None:
    """The same person may also work for another company of the group."""
    assert (await edit(client, admin, org_a.employee_id, user_id=account_id)).status_code == 200
    twin = new_hire(org_a) | {"user_id": str(account_id)}
    duplicate = await client.post(EMPLOYEES, headers=admin.headers, json=twin)
    assert error_code(duplicate) == (409, "duplicate_record")
    assert field_errors(duplicate) == {("user_id", "not_unique")}
    assert (await edit(client, admin_b, org_b.employee_id, user_id=account_id)).status_code == 200


async def test_finds_the_account_of_a_current_employee_by_code(
    db_session: AsyncSession, org_a: StaffRecords, account_id: uuid.UUID
) -> None:
    employee = await db_session.get(Employee, org_a.employee_id)
    assert employee is not None
    employee.user_id = account_id
    code = employee.employee_code
    await db_session.commit()

    found = EmployeeLogin(account_id, org_a.organization_id)
    assert await login_account(db_session, f" {code.lower()} ") == found
    assert await login_account(db_session, "SYN-NOBODY") is None
    await set_status(db_session, org_a.employee_id, "suspended")
    assert await login_account(db_session, code) == found
    await set_status(db_session, org_a.employee_id, "left", left_on=employee.joined_on)
    assert await login_account(db_session, code) is None
