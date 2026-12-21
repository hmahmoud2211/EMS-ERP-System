"""Whose contracts a narrow grant reaches (D-130, PERMISSIONS §3), their figures, and their
documents."""

import httpx

from app.modules.contracts.enums import ContractStatus
from app.modules.contracts.models import CONTRACT
from app.modules.contracts.permissions import FINANCIALS_VIEW, UPDATE, VIEW
from app.modules.contracts.tests.support import CONTRACTS, Contracting
from app.modules.sales.tests.support import reach_of
from app.modules.tenders.tests.support import LINKS
from tests.support.api import error_code, field_errors


async def test_an_engineer_sees_their_own_contracts(
    client: httpx.AsyncClient, contracting: Contracting
) -> None:
    engineer, stranger = await contracting.person(), await contracting.person()
    mine = await contracting.contract(engineer)
    theirs = await contracting.contract(stranger)
    caller = contracting.caller(engineer, VIEW, UPDATE, over=reach_of(engineer))
    listed = await client.get(CONTRACTS, headers=caller.headers)
    assert [item["id"] for item in listed.json()["items"]] == [str(mine)]
    hidden = await client.get(f"{CONTRACTS}/{theirs}", headers=caller.headers)
    assert error_code(hidden) == (404, "not_found")
    read = (await client.get(f"{CONTRACTS}/{mine}", headers=caller.headers)).json()
    assert (read["can_update"], read["can_delete"], read["can_see_financials"]) == (
        True,
        False,
        False,
    )
    handed = await client.patch(
        f"{CONTRACTS}/{mine}",
        json={"version": 1, "owner_user_id": str(stranger.user_id)},
        headers=caller.headers,
    )
    assert field_errors(handed) == {("owner_user_id", "invalid_reference")}


async def test_figures_show_where_financials_reach(
    client: httpx.AsyncClient, contracting: Contracting
) -> None:
    viewer, owner, other = [await contracting.person() for _ in range(3)]
    covered = await contracting.contract(owner)
    uncovered = await contracting.contract(other)
    contracting.caller(viewer, VIEW)
    caller = contracting.caller(viewer, FINANCIALS_VIEW, over=reach_of(owner))
    for contract_id, shown in ((covered, True), (uncovered, False)):
        read = (await client.get(f"{CONTRACTS}/{contract_id}", headers=caller.headers)).json()
        assert ("margin" in read) is shown


async def test_documents_are_linked_where_update_reaches(
    client: httpx.AsyncClient, contracting: Contracting
) -> None:
    engineer, colleague = await contracting.person(), await contracting.person()
    mine = await contracting.contract(engineer, ContractStatus.ACTIVE)
    theirs = await contracting.contract(colleague, ContractStatus.ACTIVE)
    contracting.caller(engineer, VIEW)
    contracting.caller(engineer, UPDATE, over=reach_of(engineer))
    caller = contracting.caller(engineer, "documents.view")
    document_id = await contracting.library.document(engineer, title="Synthetic signed contract")
    for contract_id, expected in ((mine, 201), (theirs, 403)):
        body = {
            "document_id": str(document_id),
            "record_type": CONTRACT,
            "record_id": str(contract_id),
        }
        response = await client.post(LINKS, json=body, headers=caller.headers)
        assert response.status_code == expected, response.text
    assert await contracting.library.linked(CONTRACT) == [mine]
