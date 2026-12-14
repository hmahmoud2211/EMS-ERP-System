"""Managers: active, in the organization, and never in a loop (DATABASE_SCHEMA §3)."""

import uuid

import httpx

from app.modules.employees.tests.api import act, edit
from app.modules.employees.tests.conftest import Chain
from app.modules.employees.tests.endpoints import EMPLOYEES, new_hire
from app.modules.employees.tests.factories import StaffRecords
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

CYCLE = (422, "employees.reporting_cycle")


async def test_the_manager_must_be_an_active_employee(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords, chain: Chain
) -> None:
    await act(client, admin, chain.low, "suspend")
    body = new_hire(org_a) | {"manager_employee_id": str(chain.low)}
    suspended = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert field_errors(suspended) == {("manager_employee_id", "inactive_reference")}

    body = new_hire(org_a) | {"manager_employee_id": str(uuid.uuid7())}
    unknown = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert field_errors(unknown) == {("manager_employee_id", "invalid_reference")}


async def test_no_one_manages_themselves(
    client: httpx.AsyncClient, admin: Caller, chain: Chain
) -> None:
    assert error_code(await edit(client, admin, chain.mid, manager_employee_id=chain.mid)) == CYCLE


async def test_no_one_reports_to_someone_below_them(
    client: httpx.AsyncClient, admin: Caller, chain: Chain
) -> None:
    for below in (chain.mid, chain.low):
        response = await edit(client, admin, chain.top, manager_employee_id=below)
        assert error_code(response) == CYCLE
    assert error_code(await edit(client, admin, chain.mid, manager_employee_id=chain.low)) == CYCLE


async def test_moves_and_clears_a_manager(
    client: httpx.AsyncClient, admin: Caller, chain: Chain
) -> None:
    moved = await edit(client, admin, chain.low, manager_employee_id=chain.top)
    assert moved.json()["manager"]["id"] == str(chain.top)
    # The old chain is gone, so `mid` may now report to `low`.
    assert (await edit(client, admin, chain.mid, manager_employee_id=chain.low)).status_code == 200
    cleared = await edit(client, admin, chain.low, manager_employee_id=None)
    assert cleared.json()["manager"] is None


async def test_an_unchanged_manager_is_not_checked_again(
    client: httpx.AsyncClient, admin: Caller, chain: Chain
) -> None:
    """A suspended manager stays on record, and other edits still go through."""
    await act(client, admin, chain.mid, "suspend")
    renamed = await edit(client, admin, chain.low, full_name_en="Synthetic Renamed")
    assert renamed.status_code == 200
    assert renamed.json()["manager"]["id"] == str(chain.mid)
