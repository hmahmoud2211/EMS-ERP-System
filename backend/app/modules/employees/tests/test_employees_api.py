"""Employee records: create, read, update, delete, and the rules HR edits are checked against."""

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.tests.api import act, edit, read, set_status
from app.modules.employees.tests.endpoints import EMPLOYEES, new_hire
from app.modules.employees.tests.factories import StaffFactories, StaffRecords
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_creates_an_employee_with_their_placement_and_manager(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    body = new_hire(org_a) | {"employee_code": " syn-new-1 ", "is_team_lead": True}
    created = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert created.status_code == 201, created.text
    employee = created.json()
    assert created.headers["Location"].endswith(f"{EMPLOYEES}/{employee['id']}")
    assert employee["employee_code"] == "SYN-NEW-1"
    placement = [employee[name]["id"] for name in ("branch", "department", "team", "job_position")]
    assert placement == [
        str(org_a.branch_id),
        str(org_a.department_id),
        str(org_a.team_id),
        str(org_a.position_id),
    ]
    assert employee["manager"]["id"] == str(org_a.employee_id)
    assert (employee["is_team_lead"], employee["is_department_head"]) == (True, False)
    expected = ("active", 1, "2026-03-01", None)
    assert (
        employee["status"],
        employee["version"],
        employee["joined_on"],
        employee["left_on"],
    ) == (expected)
    assert await read(client, admin, employee["id"]) == employee


async def test_employee_codes_are_unique_across_organizations(
    client: httpx.AsyncClient,
    admin: Caller,
    admin_b: Caller,
    org_a: StaffRecords,
    org_b: StaffRecords,
) -> None:
    """One code identifies one person in the whole group (A-010)."""
    code = (await read(client, admin, org_a.employee_id))["employee_code"]
    body = new_hire(org_b) | {"employee_code": code.lower()}
    response = await client.post(EMPLOYEES, headers=admin_b.headers, json=body)
    assert error_code(response) == (409, "duplicate_record")
    assert field_errors(response) == {("employee_code", "not_unique")}


async def test_an_employee_needs_a_name_in_either_language(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    body = new_hire(org_a) | {"full_name_en": None, "full_name_ar": None}
    unnamed = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    names = {("full_name_en", "required"), ("full_name_ar", "required")}
    assert field_errors(unnamed) == names
    params = unnamed.json()["error"]["details"][0]["params"]
    assert params == {"any_of": ["full_name_en", "full_name_ar"]}

    arabic_only = await edit(client, admin, org_a.employee_id, full_name_en=None)
    assert arabic_only.status_code == 200
    cleared = await edit(client, admin, org_a.employee_id, full_name_ar=None)
    assert field_errors(cleared) == names


async def test_required_fields_cannot_be_cleared(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    cleared = await edit(
        client, admin, org_a.employee_id, department_id=None, joined_on=None, employee_code=None
    )
    assert field_errors(cleared) == {
        ("department_id", "required"),
        ("joined_on", "required"),
        ("employee_code", "required"),
    }


async def test_patch_changes_only_the_fields_sent_at_the_current_version(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    before = await read(client, admin, org_a.employee_id)
    changed = await edit(client, admin, org_a.employee_id, work_phone="+20 100 000 0002")
    after = changed.json()
    assert (after["work_phone"], after["version"]) == ("+20 100 000 0002", 2)
    untouched = {key for key in before if key not in {"work_phone", "version", "updated_at"}}
    assert {key: after[key] for key in untouched} == {key: before[key] for key in untouched}

    url = f"{EMPLOYEES}/{org_a.employee_id}"
    stale = await client.patch(url, headers=admin.headers, json={"version": 1, "work_phone": None})
    assert error_code(stale) == (409, "version_conflict")
    assert stale.json()["error"]["details"][0]["params"] == {"current_version": 2}


async def test_a_team_lead_needs_a_team(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    body = new_hire(org_a) | {"team_id": None, "is_team_lead": True}
    without_team = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert field_errors(without_team) == {("team_id", "required")}

    assert (await edit(client, admin, org_a.employee_id, is_team_lead=True)).status_code == 200
    leaves_team = await edit(client, admin, org_a.employee_id, team_id=None)
    assert field_errors(leaves_team) == {("team_id", "required")}


async def test_a_department_has_one_active_head(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    """A suspended head keeps the flag, so reinstating them needs the post to be free again."""
    assert (
        await edit(client, admin, org_a.employee_id, is_department_head=True)
    ).status_code == 200
    # The new hire doesn't report to the head, who is suspended below.
    body = new_hire(org_a) | {"is_department_head": True, "manager_employee_id": None}
    second = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert error_code(second) == (409, "duplicate_record")
    assert field_errors(second) == {("is_department_head", "not_unique")}

    assert (await act(client, admin, org_a.employee_id, "suspend")).status_code == 200
    acting = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert acting.status_code == 201
    back = await act(client, admin, org_a.employee_id, "reinstate")
    assert field_errors(back) == {("is_department_head", "not_unique")}


async def test_a_team_has_one_active_lead(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    assert (await edit(client, admin, org_a.employee_id, is_team_lead=True)).status_code == 200
    body = new_hire(org_a) | {"is_team_lead": True}
    second = await client.post(EMPLOYEES, headers=admin.headers, json=body)
    assert error_code(second) == (409, "duplicate_record")
    assert field_errors(second) == {("is_team_lead", "not_unique")}


async def test_lists_filter_search_and_count(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: StaffFactories,
    admin: Caller,
    org_a: StaffRecords,
) -> None:
    """The full list includes suspended employees and leavers; the directory does not."""
    spare = await factories.employees.placed_in(
        db_session, org_a, team_id=None, full_name_en="Synthetic Spare Engineer"
    )
    spare_id = spare.id
    await db_session.commit()
    await set_status(db_session, spare_id, "suspended")

    everyone = await client.get(EMPLOYEES, headers=admin.headers, params={"include_total": "true"})
    assert everyone.json()["page"]["total"] == 2
    params = {"status": "suspended"}
    suspended = await client.get(EMPLOYEES, headers=admin.headers, params=params)
    assert [item["id"] for item in suspended.json()["items"]] == [str(spare_id)]
    without_team = await client.get(
        EMPLOYEES, headers=admin.headers, params={"team_id__isnull": "true"}
    )
    assert [item["id"] for item in without_team.json()["items"]] == [str(spare_id)]
    found = await client.get(EMPLOYEES, headers=admin.headers, params={"q": "spare eng"})
    assert [item["id"] for item in found.json()["items"]] == [str(spare_id)]
    item = found.json()["items"][0]
    assert set(item) == {
        "id",
        "employee_code",
        "full_name_en",
        "full_name_ar",
        "department",
        "job_position",
        "status",
        "version",
    }


async def test_deletes_only_an_employee_nothing_refers_to(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    """A mistaken record can go. Anyone with history (here, a report) ends employment instead."""
    created = (await client.post(EMPLOYEES, headers=admin.headers, json=new_hire(org_a))).json()
    manager = await client.delete(f"{EMPLOYEES}/{org_a.employee_id}", headers=admin.headers)
    assert error_code(manager) == (409, "record_in_use")

    deleted = await client.delete(f"{EMPLOYEES}/{created['id']}", headers=admin.headers)
    assert deleted.status_code == 204
    gone = await client.get(f"{EMPLOYEES}/{created['id']}", headers=admin.headers)
    assert error_code(gone) == (404, "not_found")
    assert (
        await client.delete(f"{EMPLOYEES}/{org_a.employee_id}", headers=admin.headers)
    ).status_code == 204


async def test_the_joining_date_cannot_follow_the_last_day(
    client: httpx.AsyncClient, admin: Caller, org_a: StaffRecords
) -> None:
    ended = await act(client, admin, org_a.employee_id, "end-employment", left_on="2026-06-30")
    assert ended.status_code == 200
    late = await edit(client, admin, org_a.employee_id, joined_on="2026-07-01")
    assert field_errors(late) == {("joined_on", "out_of_range")}
    same_day = await edit(client, admin, org_a.employee_id, joined_on="2026-06-30")
    assert same_day.status_code == 200
