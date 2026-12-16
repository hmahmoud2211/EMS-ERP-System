"""The employee directory: active employees' basic fields and reporting lines (PERMISSIONS §4.1)."""

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.tests.api import act, set_status
from app.modules.employees.tests.conftest import Chain
from app.modules.employees.tests.factories import JOINED_ON, StaffFactories, StaffRecords
from app.modules.users.tests.factories import UserFactory
from tests.support.access import Caller
from tests.support.api import error_code

DIRECTORY = "/api/v1/employee-directory"
ENTRY_FIELDS = {
    "id",
    "user_id",
    "full_name_en",
    "full_name_ar",
    "work_email",
    "work_phone",
    "department",
    "job_position",
    "photo_file_id",
}


async def test_lists_active_employees_with_basic_fields_only(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    chain: Chain,
) -> None:
    await set_status(db_session, chain.low, "suspended")
    await set_status(db_session, chain.mid, "left", left_on=JOINED_ON)
    response = await client.get(DIRECTORY, headers=admin.headers)
    assert [item["id"] for item in response.json()["items"]] == [str(chain.top)]
    assert set(response.json()["items"][0]) == ENTRY_FIELDS

    for hidden in (chain.low, chain.mid):
        assert error_code(await client.get(f"{DIRECTORY}/{hidden}", headers=admin.headers)) == (
            404,
            "not_found",
        )
    entry = await client.get(f"{DIRECTORY}/{chain.top}", headers=admin.headers)
    assert set(entry.json()) == ENTRY_FIELDS


async def test_lists_by_name_and_searches(
    client: httpx.AsyncClient, admin: Caller, chain: Chain
) -> None:
    listed = await client.get(DIRECTORY, headers=admin.headers)
    assert [item["id"] for item in listed.json()["items"]] == [
        str(chain.low),
        str(chain.mid),
        str(chain.top),
    ]
    found = await client.get(DIRECTORY, headers=admin.headers, params={"q": "b mid"})
    assert [item["id"] for item in found.json()["items"]] == [str(chain.mid)]


async def test_finds_the_people_who_can_sign_in(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: StaffFactories,
    org_a: StaffRecords,
    admin: Caller,
) -> None:
    """Such as to hand a task to one: someone without an account can't take it."""
    user = await UserFactory().create(db_session)
    person = await factories.employees.placed_in(db_session, org_a, user_id=user.id)
    user_id, person_id = str(user.id), str(person.id)
    await db_session.commit()
    for params in ({"user_id__isnull": "false"}, {"user_id": user_id}):
        found = await client.get(DIRECTORY, headers=admin.headers, params=params)
        assert [item["id"] for item in found.json()["items"]] == [person_id]


async def test_a_reporting_line_runs_up_the_chain_and_down_to_direct_reports(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    factories: StaffFactories,
    admin: Caller,
    org_a: StaffRecords,
    chain: Chain,
) -> None:
    peer = await factories.employees.placed_in(
        db_session, org_a, manager_employee_id=chain.mid, full_name_en="Synthetic C Peer"
    )
    away = await factories.employees.placed_in(
        db_session, org_a, manager_employee_id=chain.mid, status="suspended"
    )
    peer_id, away_id = peer.id, away.id
    await db_session.commit()

    line = (
        await client.get(f"{DIRECTORY}/{chain.mid}/reporting-line", headers=admin.headers)
    ).json()
    assert line["employee"]["id"] == str(chain.mid)
    assert [manager["id"] for manager in line["managers"]] == [str(chain.top)]
    reports = [report["id"] for report in line["direct_reports"]]
    assert reports == [str(chain.low), str(peer_id)]
    assert str(away_id) not in reports

    low = (
        await client.get(f"{DIRECTORY}/{chain.low}/reporting-line", headers=admin.headers)
    ).json()
    assert [manager["id"] for manager in low["managers"]] == [str(chain.mid), str(chain.top)]
    assert low["direct_reports"] == []


async def test_a_reporting_line_stops_at_a_manager_who_is_not_active(
    client: httpx.AsyncClient, admin: Caller, chain: Chain
) -> None:
    await act(client, admin, chain.mid, "suspend")
    low = (
        await client.get(f"{DIRECTORY}/{chain.low}/reporting-line", headers=admin.headers)
    ).json()
    assert low["managers"] == []
