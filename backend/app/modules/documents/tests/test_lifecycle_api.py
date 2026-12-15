"""Archiving, restoring, and choosing what a document is kept under (D-092)."""

import uuid
from datetime import UTC, datetime
from typing import Any

import httpx
import pytest

from app.modules.documents.enums import DocumentStatus
from app.modules.documents.permissions import RETENTION_MANAGE, UPDATE, VIEW
from app.modules.documents.tests.support import DOCUMENTS, Library
from tests.support.access import Caller
from tests.support.api import error_code, field_errors

APPLIED = datetime(2026, 12, 1, tzinfo=UTC)


async def act(
    client: httpx.AsyncClient, caller: Caller, document_id: uuid.UUID, action: str, **body: Any
) -> httpx.Response:
    return await client.post(
        f"{DOCUMENTS}/{document_id}/actions/{action}",
        headers=caller.headers,
        json={"version": 1} | body,
    )


@pytest.mark.parametrize("status", list(DocumentStatus))
async def test_what_is_not_in_approval_can_be_archived(
    client: httpx.AsyncClient, library: Library, status: DocumentStatus
) -> None:
    owner = await library.person()
    document_id = await library.document(owner, status=status)
    response = await act(client, library.caller(owner, VIEW, UPDATE), document_id, "archive")
    if status in {DocumentStatus.DRAFT, DocumentStatus.APPROVED, DocumentStatus.REJECTED}:
        assert response.json()["status"] == "archived"
    else:
        assert error_code(response) == (409, "invalid_state_transition")


@pytest.mark.parametrize(("approved", "after"), [(True, "approved"), (False, "draft")])
async def test_restoring_returns_to_what_its_version_was(
    client: httpx.AsyncClient, library: Library, approved: bool, after: str
) -> None:
    owner = await library.person()
    caller = library.caller(owner, VIEW, UPDATE)
    document_id = await library.document(
        owner, status=DocumentStatus.ARCHIVED, retention_applied_at=APPLIED
    )
    await library.version(document_id, owner, approved_at=APPLIED if approved else None)
    await library.session.commit()
    response = await act(client, caller, document_id, "restore")
    assert response.json()["status"] == after
    # Its policy is to be carried out again.
    assert (await library.reload(document_id)).retention_applied_at is None
    again = await act(client, caller, document_id, "restore", version=2)
    assert error_code(again) == (409, "invalid_state_transition")


async def test_a_retention_manager_chooses_and_lifts_the_policy(
    client: httpx.AsyncClient, library: Library
) -> None:
    caller = library.caller(await library.person(), VIEW, RETENTION_MANAGE)
    document_id = await library.document(await library.person(), retention_applied_at=APPLIED)
    policy_id = await library.policy(code="chosen")
    chosen = await act(
        client, caller, document_id, "set-retention-policy", retention_policy_id=str(policy_id)
    )
    assert chosen.json()["retention_policy"]["code"] == "chosen"
    assert (await library.reload(document_id)).retention_applied_at is None
    lifted = await act(
        client, caller, document_id, "set-retention-policy", version=2, retention_policy_id=None
    )
    assert lifted.json()["retention_policy"] is lifted.json()["retained_until"] is None


async def test_the_policy_must_be_active_unless_it_is_the_documents_already(
    client: httpx.AsyncClient, library: Library, elsewhere: Library
) -> None:
    caller = library.caller(await library.person(), VIEW, RETENTION_MANAGE)
    unused = await library.policy(active=False)
    free = await library.document(await library.person())
    under_it = await library.document(await library.person(), retention_policy_id=unused)
    cases = {unused: "inactive_reference", await elsewhere.policy(): "invalid_reference"}
    for policy_id, code in cases.items():
        response = await act(
            client, caller, free, "set-retention-policy", retention_policy_id=str(policy_id)
        )
        assert field_errors(response) == {("retention_policy_id", code)}
    response = await act(
        client, caller, under_it, "set-retention-policy", retention_policy_id=str(unused)
    )
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("action", ["archive", "restore", "submit", "withdraw"])
async def test_actions_need_the_version_the_caller_read(
    client: httpx.AsyncClient, library: Library, action: str
) -> None:
    owner = await library.person()
    document_id = await library.document(owner)
    response = await act(
        client, library.caller(owner, VIEW, UPDATE), document_id, action, version=7
    )
    assert error_code(response) == (409, "version_conflict")
