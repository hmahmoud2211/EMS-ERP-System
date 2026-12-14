"""Teams (always in a department) and job positions (in a department or organization-wide)."""

import httpx

from app.modules.organizations.tests.factories import OrgRecords
from app.modules.organizations.tests.helpers import error_code, field_errors
from tests.support.access import Caller

TEAMS = "/api/v1/teams"
POSITIONS = "/api/v1/job-positions"


async def _deactivate(client: httpx.AsyncClient, caller: Caller, url: str) -> httpx.Response:
    current = (await client.get(url, headers=caller.headers)).json()
    return await client.post(
        f"{url}/actions/deactivate", headers=caller.headers, json={"version": current["version"]}
    )


async def _new_department(client: httpx.AsyncClient, caller: Caller, code: str) -> str:
    response = await client.post(
        "/api/v1/departments", headers=caller.headers, json={"code": code, "name_en": code}
    )
    department_id: str = response.json()["id"]
    return department_id


async def test_creates_and_moves_a_team(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    body = {"code": "scada-1", "name_en": "SCADA crew", "department_id": str(org_a.department_id)}
    created = await client.post(TEAMS, headers=admin.headers, json=body)
    assert created.status_code == 201
    team = created.json()
    assert (team["code"], team["department"]["id"]) == ("SCADA-1", str(org_a.department_id))

    target = await _new_department(client, admin, "OPS")
    url = f"{TEAMS}/{team['id']}"
    moved = await client.patch(
        url, headers=admin.headers, json={"version": 1, "department_id": target}
    )
    assert moved.json()["department"]["id"] == target

    unassigned = await client.patch(
        url, headers=admin.headers, json={"version": 2, "department_id": None}
    )
    assert field_errors(unassigned) == {("department_id", "required")}


async def test_a_team_needs_an_active_department(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    missing = await client.post(TEAMS, headers=admin.headers, json={"code": "T", "name_en": "T"})
    assert field_errors(missing) == {("department_id", "required")}

    spare = await _new_department(client, admin, "SPARE")
    await _deactivate(client, admin, f"/api/v1/departments/{spare}")
    body = {"code": "T", "name_en": "T", "department_id": spare}
    inactive = await client.post(TEAMS, headers=admin.headers, json=body)
    assert field_errors(inactive) == {("department_id", "inactive_reference")}


async def test_a_team_reactivates_only_in_an_active_department(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    team = f"{TEAMS}/{org_a.team_id}"
    await _deactivate(client, admin, team)
    await _deactivate(client, admin, f"{POSITIONS}/{org_a.position_id}")
    await _deactivate(client, admin, f"/api/v1/departments/{org_a.department_id}")
    current = (await client.get(team, headers=admin.headers)).json()
    blocked = await client.post(
        f"{team}/actions/activate", headers=admin.headers, json={"version": current["version"]}
    )
    assert error_code(blocked) == (409, "organizations.parent_inactive")


async def test_team_codes_are_unique_in_the_organization(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    current = (await client.get(f"{TEAMS}/{org_a.team_id}", headers=admin.headers)).json()
    body = {"code": current["code"], "name_en": "Copy", "department_id": str(org_a.department_id)}
    duplicate = await client.post(TEAMS, headers=admin.headers, json=body)
    assert error_code(duplicate) == (409, "duplicate_record")
    assert field_errors(duplicate) == {("code", "not_unique")}


async def test_creates_an_organization_wide_position(
    client: httpx.AsyncClient, admin: Caller
) -> None:
    body = {"code": "pm", "title_ar": "مدير مشروع", "grade": " G7 "}
    created = await client.post(POSITIONS, headers=admin.headers, json=body)
    assert created.status_code == 201
    position = created.json()
    assert (position["code"], position["grade"], position["department"]) == ("PM", "G7", None)

    url = f"{POSITIONS}/{position['id']}"
    untitled = await client.patch(url, headers=admin.headers, json={"version": 1, "title_ar": None})
    assert field_errors(untitled) == {("title_en", "required"), ("title_ar", "required")}
    assert (await client.delete(url, headers=admin.headers)).status_code == 204


async def test_a_position_needs_a_title(client: httpx.AsyncClient, admin: Caller) -> None:
    response = await client.post(POSITIONS, headers=admin.headers, json={"code": "X"})
    assert field_errors(response) == {("title_en", "required"), ("title_ar", "required")}


async def test_moves_a_position_and_filters_by_department(
    client: httpx.AsyncClient, admin: Caller, org_a: OrgRecords
) -> None:
    url = f"{POSITIONS}/{org_a.position_id}"
    moved = await client.patch(
        url, headers=admin.headers, json={"version": 1, "department_id": None}
    )
    assert moved.json()["department"] is None

    params = {"department_id__isnull": "true"}
    listed = await client.get(POSITIONS, headers=admin.headers, params=params)
    assert [item["id"] for item in listed.json()["items"]] == [str(org_a.position_id)]
    in_department = await client.get(
        POSITIONS, headers=admin.headers, params={"department_id": str(org_a.department_id)}
    )
    assert in_department.json()["items"] == []
