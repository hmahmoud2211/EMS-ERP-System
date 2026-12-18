"""Whose quotations a narrow grant reaches, and whose costs (D-126, PERMISSIONS §3)."""

import httpx

from app.modules.sales.permissions import COST_VIEW, CREATE, UPDATE, VIEW
from app.modules.sales.tests.support import QUOTATIONS, Quoting, reach_of
from tests.support.api import error_code, field_errors


async def test_an_engineer_works_on_their_own_quotations(
    client: httpx.AsyncClient, quoting: Quoting
) -> None:
    engineer, colleague = await quoting.person(), await quoting.person()
    mine = await quoting.quotation(engineer)
    theirs = await quoting.quotation(colleague)
    caller = quoting.caller(engineer, VIEW, CREATE, UPDATE, COST_VIEW, over=reach_of(engineer))
    listed = await client.get(QUOTATIONS, headers=caller.headers)
    assert [item["id"] for item in listed.json()["items"]] == [str(mine)]
    assert error_code(await client.get(f"{QUOTATIONS}/{theirs}", headers=caller.headers)) == (
        404,
        "not_found",
    )
    version = (await quoting.reload(theirs)).version
    changed = await client.patch(
        f"{QUOTATIONS}/{theirs}", json={"version": version, "title": "X"}, headers=caller.headers
    )
    assert error_code(changed) == (404, "not_found")
    read = await client.get(f"{QUOTATIONS}/{mine}", headers=caller.headers)
    assert read.json()["can_see_costs"] is True
    assert read.json()["revision"]["cost_total"] == "600.0000"


async def test_costs_show_only_where_cost_view_reaches(
    client: httpx.AsyncClient, quoting: Quoting
) -> None:
    manager, engineer = await quoting.person(), await quoting.person()
    mine, theirs = await quoting.quotation(manager), await quoting.quotation(engineer)
    quoting.caller(manager, VIEW)
    caller = quoting.caller(manager, COST_VIEW, over=reach_of(manager))
    seen = {}
    for quotation_id in (mine, theirs):
        response = await client.get(f"{QUOTATIONS}/{quotation_id}", headers=caller.headers)
        seen[quotation_id] = "cost_total" in response.json()["revision"]
    assert seen == {mine: True, theirs: False}


async def test_hands_a_quotation_only_to_somebody_the_grant_covers(
    client: httpx.AsyncClient, quoting: Quoting
) -> None:
    engineer, colleague, stranger = [await quoting.person() for _ in range(3)]
    caller = quoting.caller(engineer, VIEW, UPDATE, over=reach_of(engineer, colleague))
    quotation_id = await quoting.quotation(engineer)
    url = f"{QUOTATIONS}/{quotation_id}"
    for person, accepted in ((stranger, False), (colleague, True)):
        version = (await quoting.reload(quotation_id)).version
        body = {"version": version, "owner_user_id": str(person.user_id)}
        response = await client.patch(url, json=body, headers=caller.headers)
        if accepted:
            assert response.status_code == 200, response.text
        else:
            assert field_errors(response) == {("owner_user_id", "invalid_reference")}
    assert (await quoting.reload(quotation_id)).owner_user_id == colleague.user_id
