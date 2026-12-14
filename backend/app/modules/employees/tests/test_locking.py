"""Rules that span several records take their organization's lock, so they hold under concurrency.

The test session can't run two transactions at once, so these tests check that each change holds
the right lock when it commits. PostgreSQL then makes a concurrent change wait for it.
"""

from collections.abc import Awaitable, Callable

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.employees.repositories.employees import REPORTING_LINES_LOCK
from app.modules.employees.tests.api import act, edit, set_status
from app.modules.employees.tests.conftest import Chain
from app.modules.employees.tests.endpoints import EMPLOYEES, new_hire
from app.modules.employees.tests.factories import StaffRecords
from app.shared.services.locks import lock_key
from app.shared.services.usage import USAGE_LOCK
from tests.support.access import Caller
from tests.support.locks import held_advisory_locks

type Change = Callable[
    [httpx.AsyncClient, AsyncSession, Caller, StaffRecords, Chain], Awaitable[httpx.Response]
]


async def _create(
    client: httpx.AsyncClient, _: AsyncSession, admin: Caller, org: StaffRecords, __: Chain
) -> httpx.Response:
    return await client.post(EMPLOYEES, headers=admin.headers, json=new_hire(org))


async def _move_team(
    client: httpx.AsyncClient, _: AsyncSession, admin: Caller, __: StaffRecords, chain: Chain
) -> httpx.Response:
    return await edit(client, admin, chain.low, team_id=None)


async def _change_manager(
    client: httpx.AsyncClient, _: AsyncSession, admin: Caller, __: StaffRecords, chain: Chain
) -> httpx.Response:
    return await edit(client, admin, chain.low, manager_employee_id=chain.top)


async def _end(
    client: httpx.AsyncClient, _: AsyncSession, admin: Caller, __: StaffRecords, chain: Chain
) -> httpx.Response:
    return await act(client, admin, chain.low, "end-employment", left_on="2026-06-30")


async def _reinstate(
    client: httpx.AsyncClient, session: AsyncSession, admin: Caller, _: StaffRecords, chain: Chain
) -> httpx.Response:
    await set_status(session, chain.low, "suspended")
    return await act(client, admin, chain.low, "reinstate")


CHANGES: dict[str, tuple[Change, set[str]]] = {
    "create": (_create, {USAGE_LOCK, REPORTING_LINES_LOCK}),
    "move team": (_move_team, {USAGE_LOCK}),
    "change manager": (_change_manager, {REPORTING_LINES_LOCK}),
    "end employment": (_end, {REPORTING_LINES_LOCK}),
    "reinstate": (_reinstate, {USAGE_LOCK, REPORTING_LINES_LOCK}),
}


@pytest.mark.parametrize("name", CHANGES)
async def test_a_change_holds_the_locks_of_the_rules_it_checks(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin: Caller,
    org_a: StaffRecords,
    chain: Chain,
    name: str,
) -> None:
    change, locks = CHANGES[name]
    response = await change(client, db_session, admin, org_a, chain)
    assert response.status_code in {200, 201}, response.text
    held = await held_advisory_locks(db_session)
    expected = {lock: lock_key(lock, org_a.organization_id) in held for lock in locks}
    assert expected == dict.fromkeys(locks, True)


async def test_a_rename_takes_no_lock(
    client: httpx.AsyncClient, db_session: AsyncSession, admin: Caller, org_a: StaffRecords
) -> None:
    renamed = await edit(client, admin, org_a.employee_id, full_name_en="Synthetic Renamed")
    assert renamed.status_code == 200
    assert await held_advisory_locks(db_session) == set()
