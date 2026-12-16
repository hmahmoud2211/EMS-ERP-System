"""Request helpers for the employees tests: each one reads the record's current version first."""

import uuid
from datetime import date
from typing import Any

import httpx
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.models import Employee
from app.modules.employees.tests.endpoints import EMPLOYEES
from app.modules.employees.tests.factories import EmployeeFactory
from app.modules.organizations.tests.factories import OrgRecords
from tests.support.access import Caller, GrantTable, ensure_test_user


async def read(client: httpx.AsyncClient, caller: Caller, employee_id: object) -> dict[str, Any]:
    response = await client.get(f"{EMPLOYEES}/{employee_id}", headers=caller.headers)
    assert response.status_code == 200, response.text
    record: dict[str, Any] = response.json()
    return record


async def edit(
    client: httpx.AsyncClient, caller: Caller, employee_id: object, **changes: Any
) -> httpx.Response:
    """PATCH at the current version. UUIDs and dates in `changes` are sent as strings."""
    version = (await read(client, caller, employee_id))["version"]
    body = {name: _json(value) for name, value in changes.items()} | {"version": version}
    return await client.patch(f"{EMPLOYEES}/{employee_id}", headers=caller.headers, json=body)


async def act(
    client: httpx.AsyncClient, caller: Caller, employee_id: object, action: str, **body: Any
) -> httpx.Response:
    """An employment action (`suspend`, `reinstate`, `end-employment`) at the current version."""
    version = (await read(client, caller, employee_id))["version"]
    payload = {name: _json(value) for name, value in body.items()} | {"version": version}
    url = f"{EMPLOYEES}/{employee_id}/actions/{action}"
    return await client.post(url, headers=caller.headers, json=payload)


async def set_status(
    session: AsyncSession, employee_id: uuid.UUID, status: str, left_on: date | None = None
) -> None:
    """Sets a status directly, for tests about what a status allows rather than how it's reached."""
    statement = update(Employee).where(Employee.id == employee_id)
    await session.execute(statement.values(status=status, left_on=left_on))
    await session.commit()


async def link_account(session: AsyncSession, employee_id: uuid.UUID, user_id: uuid.UUID) -> str:
    """Links the employee to an account directly; returns the employee code."""
    statement = (
        update(Employee)
        .where(Employee.id == employee_id)
        .values(user_id=user_id)
        .returning(Employee.employee_code)
    )
    code: str = (await session.execute(statement)).scalar_one()
    await session.commit()
    return code


async def linked(
    session: AsyncSession, employee_id: uuid.UUID, organization_id: uuid.UUID
) -> Caller:
    """The employee as a caller, with a synthetic account of their own and no permission."""
    user_id = uuid.uuid7()
    await ensure_test_user(session, user_id)
    await link_account(session, employee_id, user_id)
    return Caller(user_id, organization_id)


async def colleague_with(
    session: AsyncSession, records: OrgRecords, grants: GrantTable, *permissions: str, **grant: Any
) -> Caller:
    """Another employee, so a member of the organization, holding the permissions there."""
    employee = await EmployeeFactory().placed_in(
        session, records, employee_code=f"SYN-{uuid.uuid4().hex[:8].upper()}"
    )
    caller = await linked(session, employee.id, records.organization_id)
    grants.grant(caller.user_id, records.organization_id, *permissions, **grant)
    return caller


def _json(value: Any) -> Any:
    return str(value) if isinstance(value, uuid.UUID | date) else value
