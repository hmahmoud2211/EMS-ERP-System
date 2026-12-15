"""The files of generic requests: what their `file` fields take, and who may read them (D-092).

Files here are rows without bytes; `documents/tests/test_files_api.py` uploads and downloads one
of a request through real storage.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Grant, Member
from app.core.security import Principal
from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals import permissions
from app.modules.approvals.enums import ActionType, RequestStatus
from app.modules.approvals.models import (
    GENERIC_REQUEST,
    ApprovalDelegation,
    GenericRequest,
    WorkflowInstance,
)
from app.modules.approvals.repositories.instances import InstanceRepository
from app.modules.approvals.services.request_files import ATTACHMENT
from app.modules.approvals.tests.requests import (
    PURPOSE,
    draft_request,
    form_schema,
    form_version,
    request_type,
    submitted_request,
)
from app.modules.approvals.tests.support import (
    Person,
    Review,
    Staff,
    caller,
    published_workflow,
    user_step,
)
from app.shared.models.files import FileStatus, StoredFile
from app.shared.services.files.attachments import FileOwner, files_of
from app.shared.services.scope import DataScope, Reach
from tests.support.access import Caller, GrantTable
from tests.support.api import field_errors
from tests.support.files import stored_file

REQUESTS = "/api/v1/generic-requests"
QUOTES = {"key": "quotes", "type": "file", "label_en": "Quotations", "max_files": 2}
TRIP = {"key": "abroad", "type": "switch", "label_en": "Abroad"}
VISA = {
    "key": "visa",
    "type": "file",
    "label_en": "Visa",
    "visible_when": {"field": "abroad", "op": "eq", "value": True},
}


@dataclass
class Desk:
    """A requester at the form with `quotes` and, for a trip abroad, `visa`."""

    client: httpx.AsyncClient
    session: AsyncSession
    type_id: uuid.UUID
    requester: Caller
    other: Person

    async def file(self, uploader: uuid.UUID | None = None, **values: Any) -> str:
        file = await stored_file(
            self.session,
            self.requester.organization_id,
            uploader or self.requester.user_id,
            **({"purpose": ATTACHMENT.code} | values),
        )
        await self.session.commit()
        return str(file)

    async def create(self, **values: Any) -> httpx.Response:
        body = {"request_type_id": str(self.type_id), "values": values}
        return await self.client.post(REQUESTS, headers=self.requester.headers, json=body)

    async def created(self, **values: Any) -> dict[str, Any]:
        response = await self.create(**values)
        assert response.status_code == 201, response.text
        result: dict[str, Any] = response.json()
        return result

    async def save(self, request: dict[str, Any], **values: Any) -> dict[str, Any]:
        response = await self.client.patch(
            f"{REQUESTS}/{request['id']}",
            headers=self.requester.headers,
            json={"version": request["version"], "values": values},
        )
        assert response.status_code == 200, response.text
        result: dict[str, Any] = response.json()
        return result

    async def submit(self, request: dict[str, Any]) -> httpx.Response:
        return await self.client.post(
            f"{REQUESTS}/{request['id']}/actions/submit",
            headers=self.requester.headers,
            json={"version": request["version"]},
        )

    async def state(self, file_id: str) -> tuple[str, uuid.UUID | None]:
        file = await self.session.get_one(StoredFile, uuid.UUID(file_id), populate_existing=True)
        return file.status, file.entity_id


@pytest.fixture
async def desk(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    grants: GrantTable,
    staff: Staff,
    org_a: AccessRecords,
) -> Desk:
    org = org_a.organization_id
    requester, approver, other = [await staff.person() for _ in range(3)]
    workflow_id = await published_workflow(
        db_session, org, [user_step(1, approver)], entity_type=GENERIC_REQUEST
    )
    version = await form_version(db_session, org, form_schema(QUOTES, TRIP, VISA))
    kind = await request_type(db_session, org, workflow_id, version.form_definition_id)
    type_id = kind.id
    await db_session.commit()
    sender = caller(grants, org, requester, permissions.REQUESTS_CREATE)
    return Desk(client, db_session, type_id, sender, other)


def _shown(request: dict[str, Any]) -> set[str]:
    return {file["id"] for file in request["files"]}


async def test_a_request_takes_its_files_and_names_them(desk: Desk) -> None:
    first, second = await desk.file(file_name="Offer A.pdf"), await desk.file()
    request = await desk.created(quotes=[first, second])
    assert request["values"] == {"quotes": [first, second]}
    assert _shown(request) == {first, second}
    named = {file["id"]: (file["file_name"], file["status"]) for file in request["files"]}
    assert named[first] == ("Offer A.pdf", "available")
    assert await desk.state(first) == ("available", uuid.UUID(request["id"]))


async def test_a_request_gives_up_the_files_it_no_longer_names(desk: Desk) -> None:
    kept, dropped, visa = [await desk.file() for _ in range(3)]
    request = await desk.created(quotes=[kept, dropped], abroad=True, visa=[visa])
    assert _shown(request) == {kept, dropped, visa}
    # Saved without one of its quotations, and no longer abroad, which hides the visa.
    saved = await desk.save(request, quotes=[kept], abroad=False, visa=[visa])
    assert _shown(saved) == {kept}
    assert [await desk.state(file_id) for file_id in (kept, dropped, visa)] == [
        ("available", uuid.UUID(request["id"])),
        ("released", None),
        ("released", None),
    ]
    assert _shown(await desk.save(saved)) == set()
    assert await desk.state(kept) == ("released", None)


async def test_a_deleted_draft_gives_up_its_files(desk: Desk) -> None:
    file_id, elsewhere = await desk.file(), await desk.file()
    request, other = await desk.created(quotes=[file_id]), await desk.created(quotes=[elsewhere])
    response = await desk.client.delete(
        f"{REQUESTS}/{request['id']}", headers=desk.requester.headers
    )
    assert response.status_code == 204
    assert await desk.state(file_id) == ("released", None)
    assert await desk.state(elsewhere) == ("available", uuid.UUID(other["id"]))


async def test_a_request_takes_only_its_requesters_usable_attachments(desk: Desk) -> None:
    mine = await desk.file()
    taken = await desk.file()
    await desk.created(quotes=[taken])
    for refused in (
        str(uuid.uuid7()),
        await desk.file(desk.other.user_id),
        await desk.file(purpose="documents.version"),
        await desk.file(status=FileStatus.REJECTED, rejection="malware"),
        taken,
    ):
        response = await desk.create(abroad=True, quotes=[mine, refused], visa=[])
        assert field_errors(response) == {("values.quotes", "invalid_reference")}
        assert await desk.state(mine) == ("available", None)
    response = await desk.create(abroad=True, quotes=[mine], visa=[taken])
    assert field_errors(response) == {("values.visa", "invalid_reference")}


async def test_a_file_waiting_for_its_scan_may_be_sent_but_not_an_infected_one(desk: Desk) -> None:
    waiting, infected = [await desk.file(status=FileStatus.PENDING_SCAN) for _ in range(2)]
    sent = await desk.submit(await desk.created(quotes=[waiting]))
    assert sent.status_code == 200, sent.text
    assert [file["status"] for file in sent.json()["files"]] == ["pending_scan"]
    draft = await desk.created(quotes=[infected])
    file = await desk.session.get_one(StoredFile, uuid.UUID(infected), populate_existing=True)
    file.status, file.rejection = FileStatus.REJECTED, "malware"
    await desk.session.commit()
    refused = await desk.submit(draft)
    assert field_errors(refused) == {("values.quotes", "invalid_reference")}


@dataclass
class Readers:
    """Asks the request's `MayRead` about people, each holding some codes."""

    review: Review
    grants: GrantTable

    async def may_read(
        self, person: Person, record: GenericRequest, *codes: str, reach: Reach | None = None
    ) -> bool:
        scope = DataScope.ORGANIZATION if reach is None else DataScope.DEPARTMENT
        organization_id, session = record.organization_id, self.review.session
        self.grants.grants.pop((person.user_id, organization_id), None)
        self.grants.grant(person.user_id, organization_id, *codes, scope=scope, reach=reach)
        principal = Principal(user_id=person.user_id)

        async def lookup(permission: str) -> Grant | None:
            return await self.grants.resolve(session, principal, organization_id, permission)

        reader = self.review.registry.files.owners[GENERIC_REQUEST]
        return await reader(session, Member(principal, organization_id, lookup), record.id)


@pytest.fixture
def readers(review: Review, grants: GrantTable) -> Readers:
    return Readers(review, grants)


async def _instance(review: Review, record: GenericRequest) -> WorkflowInstance:
    repository = InstanceRepository(review.session, record.organization_id)
    instance = await repository.latest_for(GENERIC_REQUEST, record.id)
    assert instance is not None
    return instance


async def _sent(review: Review, requester: Person, *approvers: Person) -> GenericRequest:
    session, org = review.session, review.organization_id
    steps = [user_step(order, person) for order, person in enumerate(approvers, 1)]
    workflow_id = await published_workflow(session, org, steps, entity_type=GENERIC_REQUEST)
    version = await form_version(session, org, form_schema(PURPOSE))
    kind = await request_type(session, org, workflow_id, version.form_definition_id)
    return await submitted_request(session, review.registry, kind, version, requester)


async def test_whoever_has_a_task_of_the_request_reads_its_files(
    staff: Staff, review: Review, readers: Readers
) -> None:
    requester, first, second, stranger = [await staff.person() for _ in range(4)]
    record = await _sent(review, requester, first, second)
    act = permissions.TASKS_ACT

    async def reading() -> list[bool]:
        people = (requester, first, second, stranger)
        return [await readers.may_read(person, record, act) for person in people]

    assert await reading() == [True, True, False, False]
    instance = await _instance(review, record)
    await review.decide(instance, first)
    assert await reading() == [True, True, True, False]
    await review.decide(instance, second, ActionType.REJECT, "Synthetic reason")
    # They may still open their decided tasks, and so what they decided on.
    assert await reading() == [True, True, True, False]
    assert not await readers.may_read(first, record)  # No longer an approver at all.


async def test_a_delegate_reads_the_files_while_the_delegation_runs(
    staff: Staff, review: Review, readers: Readers
) -> None:
    requester, approver, delegate, later = [await staff.person() for _ in range(4)]
    record = await _sent(review, requester, approver)
    now = datetime.now(UTC)
    for person, starts_at in ((delegate, now), (later, now + timedelta(days=1))):
        review.session.add(
            ApprovalDelegation(
                organization_id=record.organization_id,
                delegator_user_id=approver.user_id,
                delegate_user_id=person.user_id,
                starts_at=starts_at,
                ends_at=now + timedelta(days=2),
            )
        )
    await review.session.flush()
    assert await readers.may_read(delegate, record, permissions.TASKS_ACT)
    assert not await readers.may_read(later, record, permissions.TASKS_ACT)


async def test_an_overseer_reads_the_files_of_requests_in_reach_once_they_are_sent(
    staff: Staff, review: Review, readers: Readers
) -> None:
    requester, approver, overseer = [await staff.person() for _ in range(3)]
    record = await _sent(review, requester, approver)
    view = permissions.REQUESTS_VIEW
    assert await readers.may_read(overseer, record, view)
    theirs = Reach(user_ids=frozenset({requester.user_id}))
    assert await readers.may_read(overseer, record, view, reach=theirs)
    others = Reach(user_ids=frozenset({approver.user_id}))
    assert not await readers.may_read(overseer, record, view, reach=others)
    assert not await readers.may_read(overseer, record, permissions.REQUESTS_CREATE)
    # A draft is nobody else's business yet.
    session, org = review.session, review.organization_id
    version = await form_version(session, org)
    workflow_id = await published_workflow(
        session, org, [user_step(1, approver)], entity_type=GENERIC_REQUEST
    )
    kind = await request_type(session, org, workflow_id, version.form_definition_id)
    draft = await draft_request(session, kind, version, requester)
    assert draft.status == RequestStatus.DRAFT
    assert await readers.may_read(requester, draft)
    assert not await readers.may_read(overseer, draft, view)
    assert not await readers.may_read(approver, draft, permissions.TASKS_ACT)


async def test_a_request_of_another_organization_is_nobodys(
    staff: Staff, review: Review, readers: Readers, org_b: AccessRecords
) -> None:
    requester, approver = await staff.person(), await staff.person()
    record = await _sent(review, requester, approver)
    reader = review.registry.files.owners[GENERIC_REQUEST]
    elsewhere = Member(Principal(user_id=requester.user_id), org_b.organization_id)
    assert not await reader(review.session, elsewhere, record.id)
    owner = FileOwner(org_b.organization_id, GENERIC_REQUEST, record.id)
    assert await files_of(review.session, owner) == []
