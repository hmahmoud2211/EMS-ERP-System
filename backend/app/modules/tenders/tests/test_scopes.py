"""Whose tenders a narrow grant reaches (D-129, PERMISSIONS §3), and their documents."""

import httpx

from app.modules.documents.models import DocumentLink
from app.modules.sales.tests.support import reach_of
from app.modules.tenders.models import TENDER
from app.modules.tenders.permissions import CREATE, DOCUMENTS_MANAGE, UPDATE, VIEW
from app.modules.tenders.tests.support import LINKS, TENDERS, Tendering
from tests.support.api import error_code, field_errors


async def test_an_engineer_works_on_their_teams_tenders(
    client: httpx.AsyncClient, tendering: Tendering
) -> None:
    engineer, teammate, stranger = [await tendering.person() for _ in range(3)]
    ours = [await tendering.tender(engineer), await tendering.tender(teammate)]
    theirs = await tendering.tender(stranger)
    team = reach_of(engineer, teammate)
    caller = tendering.caller(engineer, VIEW, CREATE, UPDATE, "crm.view", over=team)
    listed = await client.get(TENDERS, headers=caller.headers)
    assert {item["id"] for item in listed.json()["items"]} == {str(each) for each in ours}
    hidden = await client.get(f"{TENDERS}/{theirs}", headers=caller.headers)
    assert error_code(hidden) == (404, "not_found")
    read = await client.get(f"{TENDERS}/{ours[1]}", headers=caller.headers)
    assert read.json()["can_update"] is True
    assert read.json()["can_submit"] is False
    handed = await client.patch(
        f"{TENDERS}/{ours[1]}",
        json={"version": 1, "owner_user_id": str(stranger.user_id)},
        headers=caller.headers,
    )
    assert field_errors(handed) == {("owner_user_id", "invalid_reference")}


async def test_documents_are_linked_where_documents_manage_reaches(
    client: httpx.AsyncClient, tendering: Tendering
) -> None:
    engineer, colleague = await tendering.person(), await tendering.person()
    mine, theirs = await tendering.tender(engineer), await tendering.tender(colleague)
    tendering.caller(engineer, VIEW)
    tendering.caller(engineer, DOCUMENTS_MANAGE, over=reach_of(engineer))
    caller = tendering.caller(engineer, "documents.view")
    document_id = await tendering.library.document(engineer, title="Synthetic method statement")
    for tender_id, expected in ((mine, 201), (theirs, 403)):
        body = {"document_id": str(document_id), "record_type": TENDER, "record_id": str(tender_id)}
        response = await client.post(LINKS, json=body, headers=caller.headers)
        assert response.status_code == expected, response.text
    links = await tendering.office.all(DocumentLink, DocumentLink.record_type == TENDER)
    assert [link.record_id for link in links] == [mine]
