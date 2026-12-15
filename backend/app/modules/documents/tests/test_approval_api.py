"""Sending documents for approval, over the API, with the real engine (D-089, D-092)."""

import uuid
from dataclasses import dataclass
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.models import WorkflowInstance
from app.modules.approvals.permissions import TASKS_ACT
from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import Person, published_workflow, user_step
from app.modules.documents.enums import Confidentiality, DocumentStatus
from app.modules.documents.models import DOCUMENT_TYPE, DocumentVersion
from app.modules.documents.permissions import UPDATE, VIEW
from app.modules.documents.tests.support import DOCUMENTS, Library, switched_on
from app.shared.models.files import FileStatus
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from tests.support.access import Caller
from tests.support.api import error_code, field_errors
from tests.support.http import app_of

TASKS = "/api/v1/approval-tasks"


@dataclass
class Desk:
    """An owner's document, and the one who approves the organization's documents."""

    client: httpx.AsyncClient
    library: Library
    owner: Person
    approver: Person
    document_id: uuid.UUID

    @property
    def caller(self) -> Caller:
        return self.library.caller(self.owner, VIEW, UPDATE)

    async def act(self, action: str, caller: Caller | None = None, **body: Any) -> httpx.Response:
        caller = caller or self.caller
        body = {"version": (await self.library.reload(self.document_id)).version} | body
        return await self.client.post(
            f"{DOCUMENTS}/{self.document_id}/actions/{action}", headers=caller.headers, json=body
        )

    async def decide(self, action: str, person: Person | None = None) -> httpx.Response:
        person = person or self.approver
        caller = self.library.caller(person, TASKS_ACT)
        task_id = await self.library.task_of(person)
        return await self.client.post(
            f"{TASKS}/{task_id}/actions/{action}",
            headers=caller.headers,
            json={"comment": "Synthetic reason"},
        )

    async def status(self) -> str:
        return (await self.library.reload(self.document_id)).status


@pytest.fixture
async def desk(client: httpx.AsyncClient, library: Library) -> Desk:
    owner, approver = await library.person(), await library.person()
    return Desk(client, library, owner, approver, await library.document(owner))


async def instance_of(session: AsyncSession, document_id: uuid.UUID) -> WorkflowInstance:
    statement = select(WorkflowInstance).where(WorkflowInstance.entity_id == document_id)
    return (await session.execute(statement.execution_options(populate_existing=True))).scalar_one()


async def approved_at(session: AsyncSession, document_id: uuid.UUID) -> list[bool]:
    """Whether each version was approved, oldest first."""
    statement = (
        select(DocumentVersion.approved_at)
        .where(DocumentVersion.document_id == document_id)
        .order_by(DocumentVersion.version_no)
    )
    return [moment is not None for moment in (await session.execute(statement)).scalars()]


async def test_an_approval_marks_the_document_and_the_version_it_was_about(
    desk: Desk, db_session: AsyncSession
) -> None:
    await desk.library.version(desk.document_id, desk.owner)
    await desk.library.approved_by(desk.approver)
    response = await desk.act("submit")
    assert response.status_code == 200, response.text
    document = response.json()
    assert (document["status"], document["approval"]["status"]) == ("in_review", "in_review")
    decided = await desk.decide("approve")
    assert decided.status_code == 200, decided.text
    assert await desk.status() == "approved"
    assert await approved_at(db_session, desk.document_id) == [False, True]


@pytest.mark.parametrize(("action", "after"), [("reject", "rejected"), ("return", "returned")])
async def test_a_refusal_changes_no_version(
    desk: Desk, db_session: AsyncSession, action: str, after: str
) -> None:
    await desk.library.approved_by(desk.approver)
    await desk.act("submit")
    assert (await desk.decide(action)).status_code == 200
    assert await desk.status() == after
    assert await approved_at(db_session, desk.document_id) == [False]


async def test_approvers_see_the_number_and_never_the_title(
    desk: Desk, db_session: AsyncSession
) -> None:
    await desk.library.approved_by(desk.approver)
    await desk.act("submit")
    document = await desk.library.reload(desk.document_id)
    instance = await instance_of(db_session, desk.document_id)
    assert instance.reference == document.number
    assert document.title not in str(instance.facts)


async def test_workflows_route_by_the_stricter_level_and_the_category(
    desk: Desk, db_session: AsyncSession
) -> None:
    folder_id = await desk.library.folder(level=Confidentiality.CONFIDENTIAL)
    category_id = await desk.library.category(code="contracts")
    desk.document_id = await desk.library.document(
        desk.owner, folder_id=folder_id, category_id=category_id
    )
    await desk.library.approved_by(desk.approver)
    assert (await desk.act("submit")).status_code == 200
    facts = (await instance_of(db_session, desk.document_id)).facts
    assert (facts["confidentiality"], facts["category"]) == ("confidential", "contracts")


async def test_whoever_uploaded_the_version_cannot_approve_it(desk: Desk) -> None:
    """Here the owner submits what the only approver uploaded, so nobody is left to decide."""
    await desk.library.version(desk.document_id, desk.approver)
    await desk.library.approved_by(desk.approver)
    await desk.act("submit")
    assert await desk.status() == "in_review"
    caller = desk.library.caller(desk.approver, TASKS_ACT)
    inbox = await desk.client.get(TASKS, headers=caller.headers)
    assert inbox.json()["items"] == []


async def test_the_owner_cannot_approve_what_someone_else_submits(desk: Desk) -> None:
    editor = desk.library.caller(await desk.library.person(), VIEW, UPDATE)
    await desk.library.approved_by(desk.owner)
    assert (await desk.act("submit", editor)).status_code == 200
    caller = desk.library.caller(desk.owner, TASKS_ACT)
    inbox = await desk.client.get(TASKS, headers=caller.headers)
    assert inbox.json()["items"] == []


async def test_a_returned_document_goes_back_to_the_same_approval(
    desk: Desk, db_session: AsyncSession
) -> None:
    await desk.library.approved_by(desk.approver)
    await desk.act("submit")
    await desk.decide("return")
    await desk.library.approved_by(desk.approver)  # A second way, which would need a choice.
    editor = desk.library.caller(await desk.library.person(), VIEW, UPDATE)
    response = await desk.act("submit", editor)
    assert response.status_code == 200, response.text
    instance = await instance_of(db_session, desk.document_id)
    assert (instance.status, instance.requester_user_id) == ("in_review", desk.owner.user_id)
    assert (await desk.decide("approve")).status_code == 200
    assert await desk.status() == "approved"


async def test_whoever_uploads_the_correction_cannot_approve_it(
    desk: Desk, db_session: AsyncSession
) -> None:
    """The approval stays the owner's, and now the corrected version is somebody else's work."""
    editor = await desk.library.person()
    await desk.library.approved_by(desk.approver)
    await desk.act("submit")
    await desk.decide("return")
    await desk.library.version(desk.document_id, editor)
    response = await desk.act("submit", desk.library.caller(editor, VIEW, UPDATE))
    assert response.status_code == 200, response.text
    instance = await instance_of(db_session, desk.document_id)
    assert instance.requester_user_id == desk.owner.user_id
    assert instance.prepared_by_user_id == editor.user_id


async def only_restricted_ones_need_a_decision(desk: Desk) -> None:
    session, organization_id = desk.library.session, desk.library.organization_id
    condition = {"field": "confidentiality", "op": "eq", "value": "restricted"}
    steps = [user_step(1, desk.approver, condition=condition)]
    workflow_id = await published_workflow(
        session, organization_id, steps, entity_type=DOCUMENT_TYPE
    )
    await request_type(session, organization_id, workflow_id, None, entity_type=DOCUMENT_TYPE)
    await session.commit()


async def test_a_document_no_step_applies_to_is_approved_at_once(
    desk: Desk, db_session: AsyncSession
) -> None:
    await only_restricted_ones_need_a_decision(desk)
    response = await desk.act("submit")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "approved"
    assert await approved_at(db_session, desk.document_id) == [True]


async def test_a_correction_no_step_applies_to_any_more_is_approved_at_once(desk: Desk) -> None:
    await only_restricted_ones_need_a_decision(desk)
    document = await desk.library.reload(desk.document_id)
    document.confidentiality = Confidentiality.RESTRICTED
    await desk.library.session.commit()
    await desk.act("submit")
    assert (await desk.decide("return")).status_code == 200
    document = await desk.library.reload(desk.document_id)
    document.confidentiality = Confidentiality.INTERNAL
    await desk.library.session.commit()
    response = await desk.act("submit")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "approved"


async def test_several_request_types_need_a_choice(desk: Desk, db_session: AsyncSession) -> None:
    kinds = [await desk.library.approved_by(desk.approver) for _ in range(2)]
    chosen = kinds[1].id
    unchosen = await desk.act("submit")
    assert field_errors(unchosen) == {("request_type_id", "required")}
    unknown = await desk.act("submit", request_type_id=str(uuid.uuid7()))
    assert field_errors(unknown) == {("request_type_id", "invalid_reference")}
    assert (await desk.act("submit", request_type_id=str(chosen))).status_code == 200
    assert (await instance_of(db_session, desk.document_id)).request_type_id == chosen


async def test_without_a_request_type_there_is_no_approval(desk: Desk) -> None:
    assert error_code(await desk.act("submit")) == (409, "documents.approval_unavailable")
    assert await desk.status() == "draft"


async def test_with_approvals_off_there_is_no_approval(desk: Desk) -> None:
    await desk.library.approved_by(desk.approver)
    registry: ModuleRegistry = app_of(desk.client).state.registry
    off = FeatureFlagDefinition("module.approvals", default=False)
    registry.feature_flags[off.key] = off
    assert error_code(await desk.act("submit")) == (409, "documents.approval_unavailable")
    switched_on(registry)
    assert (await desk.act("submit")).status_code == 200


async def test_a_file_waiting_for_its_scan_is_not_sent(desk: Desk) -> None:
    await desk.library.approved_by(desk.approver)
    desk.document_id = await desk.library.document(
        desk.owner, file={"status": FileStatus.PENDING_SCAN}
    )
    assert error_code(await desk.act("submit")) == (409, "documents.file_not_ready")


@pytest.mark.parametrize(
    "status",
    [s for s in DocumentStatus if s not in {DocumentStatus.DRAFT, DocumentStatus.RETURNED}],
)
async def test_only_a_draft_or_a_returned_document_is_sent(
    desk: Desk, status: DocumentStatus
) -> None:
    await desk.library.approved_by(desk.approver)
    desk.document_id = await desk.library.document(desk.owner, status=status)
    assert error_code(await desk.act("submit")) == (409, "invalid_state_transition")


async def test_withdrawing_makes_it_a_draft_where_the_workflow_allows_it(desk: Desk) -> None:
    await desk.library.approved_by(desk.approver)
    await desk.act("submit")
    assert error_code(await desk.act("withdraw")) == (409, "approvals.cancel_in_review_forbidden")
    await desk.decide("return")
    response = await desk.act("withdraw", comment="No longer needed")
    assert response.status_code == 200, response.text
    assert (response.json()["status"], response.json()["approval"]["status"]) == (
        "draft",
        "cancelled",
    )
    assert error_code(await desk.act("withdraw")) == (409, "invalid_state_transition")


async def test_an_approver_reads_the_document_only_while_it_is_in_approval(desk: Desk) -> None:
    """Without any documents permission, and whatever its level."""
    desk.document_id = await desk.library.document(
        desk.owner, confidentiality=Confidentiality.RESTRICTED
    )
    later, stranger = await desk.library.person(), await desk.library.person()
    await desk.library.approved_by(desk.approver, later)
    url = f"{DOCUMENTS}/{desk.document_id}"
    file_id = await desk.library.version(desk.document_id, desk.owner)
    await desk.library.session.commit()

    async def seen_by(person: Person) -> set[int]:
        """The document, its versions, and the file of one: open or closed together."""
        caller = desk.library.caller(person)
        pages = (url, f"{url}/versions", f"/api/v1/files/{file_id}")
        return {(await desk.client.get(page, headers=caller.headers)).status_code for page in pages}

    assert await seen_by(desk.approver) == {404}
    await desk.act("submit")
    assert await seen_by(desk.approver) == {200}
    assert await seen_by(later) == {404}  # Not their turn yet.
    assert await seen_by(stranger) == {404}
    await desk.decide("approve")
    assert await seen_by(desk.approver) == {200}
    assert await seen_by(later) == {200}
    await desk.decide("approve", later)
    assert await desk.status() == "approved"
    assert await seen_by(desk.approver) == {404}
    assert await seen_by(later) == {404}


async def test_an_approver_reads_but_changes_nothing(desk: Desk) -> None:
    await desk.library.approved_by(desk.approver)
    await desk.act("submit")
    caller = desk.library.caller(desk.approver, UPDATE)  # Over everyone, but without `view`.
    page = await desk.client.get(f"{DOCUMENTS}/{desk.document_id}", headers=caller.headers)
    assert (page.json()["can_update"], page.json()["can_delete"]) == (False, False)
    assert error_code(await desk.act("withdraw", caller)) == (403, "permission_denied")
