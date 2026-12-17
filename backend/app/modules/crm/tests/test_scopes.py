"""Who sees and changes which customers: those whose account manager their grant covers (D-121,
PERMISSIONS §3)."""

import httpx

from app.modules.crm.permissions import CREATE, DELETE, UPDATE, VIEW
from app.modules.crm.tests.support import CUSTOMERS, SalesOffice, listed, reach_of
from app.modules.organizations.interface import Department
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller
from tests.support.api import error_code, field_errors


async def test_a_sales_engineer_sees_and_keeps_their_own(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    engineer, colleague = await office.person(), await office.person()
    caller = office.caller(engineer, VIEW, CREATE, UPDATE, over=reach_of(engineer))
    mine, theirs = await office.customer(engineer), await office.customer(colleague)
    assert await listed(client, caller) == [mine]
    hidden = await client.get(f"{CUSTOMERS}/{theirs}", headers=caller.headers)
    assert error_code(hidden) == (404, "not_found")
    body = (await client.get(f"{CUSTOMERS}/{mine}", headers=caller.headers)).json()
    assert (body["can_update"], body["can_delete"]) == (True, False)


async def test_a_department_heads_grant_reaches_its_peoples_customers(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    department_id = await office.staff.department()
    head = await office.person(department_id=department_id)
    member = await office.person(department_id=department_id)
    stranger = await office.person()
    department = await office.session.get_one(Department, department_id)
    path = Reach(department_paths=frozenset({department.path}))
    caller = office.caller(head, VIEW, over=path)
    theirs = await office.customer(member)
    await office.customer(stranger)
    assert await listed(client, caller) == [theirs]


async def test_nobody_hands_a_customer_to_somebody_out_of_their_reach(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    engineer, colleague, stranger = [await office.person() for _ in range(3)]
    caller = office.caller(engineer, VIEW, UPDATE, over=reach_of(engineer, colleague))
    customer_id = await office.customer(engineer)

    async def hand_to(user_id: object, version: int) -> httpx.Response:
        body = {"version": version, "owner_user_id": str(user_id)}
        url = f"{CUSTOMERS}/{customer_id}"
        return await client.patch(url, json=body, headers=caller.headers)

    refused = await hand_to(stranger.user_id, 1)
    assert field_errors(refused) == {("owner_user_id", "invalid_reference")}
    given = await hand_to(colleague.user_id, 1)
    assert given.json()["owner"]["id"] == str(colleague.user_id)


async def test_the_whole_group_is_everybodys_customers(
    client: httpx.AsyncClient, office: SalesOffice
) -> None:
    person = await office.person()
    office.grants.grant(person.user_id, office.organization_id, VIEW, DELETE, scope=DataScope.ALL)
    customer_id = await office.customer(await office.person())
    caller = Caller(person.user_id, office.organization_id)
    assert await listed(client, caller) == [customer_id]
    gone = await client.delete(f"{CUSTOMERS}/{customer_id}", headers=caller.headers)
    assert gone.status_code == 204
