"""Employment status actions: suspend, reinstate, and end (API_CONVENTIONS §2)."""

import httpx

from app.modules.employees.tests.api import act
from app.modules.employees.tests.conftest import Chain
from app.modules.employees.tests.factories import StaffRecords
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

INVALID = (409, "invalid_state_transition")


async def test_suspends_and_reinstates(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    suspended = await act(client, admin, org_a.employee_id, "suspend")
    assert (suspended.json()["status"], suspended.json()["version"]) == ("suspended", 2)
    assert error_code(await act(client, admin, org_a.employee_id, "suspend")) == INVALID

    reinstated = await act(client, admin, org_a.employee_id, "reinstate")
    assert (reinstated.json()["status"], reinstated.json()["version"]) == ("active", 3)
    assert error_code(await act(client, admin, org_a.employee_id, "reinstate")) == INVALID


async def test_ends_employment_and_reinstates_a_former_employee(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    ended = await act(client, admin, org_a.employee_id, "end-employment", left_on="2026-06-30")
    assert (ended.json()["status"], ended.json()["left_on"]) == ("left", "2026-06-30")
    again = await act(client, admin, org_a.employee_id, "end-employment", left_on="2026-07-01")
    assert error_code(again) == INVALID
    assert error_code(await act(client, admin, org_a.employee_id, "suspend")) == INVALID

    rehired = await act(client, admin, org_a.employee_id, "reinstate")
    assert (rehired.json()["status"], rehired.json()["left_on"]) == ("active", None)


async def test_a_suspended_employee_can_leave(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    await act(client, admin, org_a.employee_id, "suspend")
    ended = await act(client, admin, org_a.employee_id, "end-employment", left_on="2026-01-04")
    assert ended.json()["status"] == "left"


async def test_the_last_day_cannot_precede_the_joining_date(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    early = await act(client, admin, org_a.employee_id, "end-employment", left_on="2026-01-03")
    assert error_code(early) == (422, "validation_error")
    assert field_errors(early) == {("left_on", "out_of_range")}


async def test_actions_need_the_current_version(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    url = f"/api/v1/employees/{org_a.employee_id}/actions/suspend"
    stale = await client.post(url, headers=admin.headers, json={"version": 7})
    assert error_code(stale) == (409, "version_conflict")
    missing = await client.post(url, headers=admin.headers, json={})
    assert field_errors(missing) == {("version", "required")}


async def test_reinstating_needs_an_active_placement(
    client: httpx.AsyncClient, admin: Caller, structure_admin: Caller, org_a: StaffRecords
) -> None:
    """A team can close once only former members remain; bringing one back needs it open."""
    await act(client, admin, org_a.employee_id, "end-employment", left_on="2026-06-30")
    team = f"/api/v1/teams/{org_a.team_id}"
    closed = await client.post(
        f"{team}/actions/deactivate", headers=structure_admin.headers, json={"version": 1}
    )
    assert closed.status_code == 200, closed.text

    blocked = await act(client, admin, org_a.employee_id, "reinstate")
    assert error_code(blocked) == (409, "employees.placement_inactive")

    await client.post(
        f"{team}/actions/activate", headers=structure_admin.headers, json={"version": 2}
    )
    assert (await act(client, admin, org_a.employee_id, "reinstate")).status_code == 200


async def test_reinstating_needs_an_active_manager(
    client: httpx.AsyncClient, admin: Caller, chain: Chain
) -> None:
    await act(client, admin, chain.low, "end-employment", left_on="2026-06-30")
    await act(client, admin, chain.mid, "end-employment", left_on="2026-06-30")
    blocked = await act(client, admin, chain.low, "reinstate")
    assert error_code(blocked) == (409, "employees.placement_inactive")


async def test_ending_employment_needs_the_direct_reports_moved(
    client: httpx.AsyncClient, admin: Caller, chain: Chain
) -> None:
    """Suspended reports still count; former employees don't."""
    await act(client, admin, chain.low, "suspend")
    blocked = await act(client, admin, chain.mid, "end-employment", left_on="2026-06-30")
    assert error_code(blocked) == (409, "employees.has_direct_reports")

    await act(client, admin, chain.low, "end-employment", left_on="2026-06-30")
    ended = await act(client, admin, chain.mid, "end-employment", left_on="2026-06-30")
    assert ended.status_code == 200, ended.text
