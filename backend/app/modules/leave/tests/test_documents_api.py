"""The papers of a leave (D-107), and who may open them. They are rows without bytes: uploads and
downloads are the documents module's, with its tests. It is a Sunday in March."""

import uuid
from collections.abc import AsyncIterator
from typing import Any

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules.approvals.tests.support import Person
from app.modules.documents.tests.support import MODULES as DOCUMENTS
from app.modules.leave.permissions import DOCUMENTS_VIEW, REQUESTS_MANAGE, VIEW
from app.modules.leave.tests.desk import ENTRIES, MODULES, REQUESTS, Desk, asking, switched_on
from app.shared.models.audit import AuditEvent
from tests.support.access import Caller, GrantTable
from tests.support.api import error_code, field_errors
from tests.support.files import stored_file
from tests.support.http import module_client


@pytest.fixture
async def client(
    settings: Settings, db_session: AsyncSession, grants: GrantTable
) -> AsyncIterator[httpx.AsyncClient]:
    """With the module that files are opened through."""
    modules = (*DOCUMENTS, *(each for each in MODULES if each not in DOCUMENTS))
    async with module_client(
        settings, db_session, grants, *modules, extend=switched_on
    ) as test_client:
        yield test_client


async def upload(desk: Desk, by: Person | Caller, purpose: str = "leave.document") -> str:
    session = desk.workforce.session
    file_id = await stored_file(session, desk.organization_id, by.user_id, purpose=purpose)
    await session.commit()
    return str(file_id)


async def opens(desk: Desk, reader: Person | Caller, file_id: str) -> bool:
    caller = desk.caller(reader) if isinstance(reader, Person) else reader
    response = await desk.client.get(f"/api/v1/files/{file_id}", headers=caller.headers)
    if response.status_code == 200:
        return True
    assert error_code(response) == (404, "not_found")
    return False


def names(leave: dict[str, Any]) -> list[str]:
    return [each["id"] for each in leave["confidential"]["files"]]


async def test_long_leave_needs_a_document(desk: Desk, person: Person, approver: Person) -> None:
    sick = await desk.annual(document_after_days=1)
    refused = await desk.post(REQUESTS, person, asking(sick, 7, 8))
    assert error_code(refused) == (409, "leave.document_required")
    assert field_errors(refused) == {("file_ids", "required")}
    paper = await upload(desk, person)
    leave = await desk.asked(person, asking(sick, 7, 8, file_ids=[paper]))
    assert names(leave) == [paper]
    await desk.asked(person, asking(sick, 14))


async def test_who_opens_a_document(desk: Desk, person: Person, approver: Person) -> None:
    """Whoever sees leave doesn't see its papers."""
    annual, paper = await desk.annual(), await upload(desk, person)
    leave = await desk.asked(person, asking(annual, 7, file_ids=[paper]))
    people = [await desk.workforce.person() for _ in range(3)]
    viewer = desk.workforce.caller(people[0], VIEW, REQUESTS_MANAGE)
    holder = desk.workforce.caller(people[1], DOCUMENTS_VIEW)
    for reader, may in (
        (person, True),
        (approver, True),
        (holder, True),
        (viewer, False),
        (people[2], False),
    ):
        assert await opens(desk, reader, paper) is may
    # Whoever decided it has seen them.
    await desk.decide(approver)
    assert (await desk.read(person, leave))["status"] == "approved"
    assert not await opens(desk, approver, paper)


async def test_a_certificate_may_follow(
    desk: Desk, person: Person, approver: Person, hr: Caller
) -> None:
    """Once the employee is back, say: to what is there, and never instead of it."""
    annual = await desk.annual()
    first, second, third = [await upload(desk, person) for _ in range(3)]
    leave = await desk.approved(person, approver, asking(annual, 7, file_ids=[first]))
    added = await desk.act(person, leave, "add-documents", file_ids=[second, first])
    assert added.status_code == 200, added.text
    assert names(added.json()) == [first, second]
    from_hr = await upload(desk, hr)
    added = await desk.act(hr, added.json(), "add-documents", file_ids=[from_hr])
    assert names(added.json()) == [first, second, from_hr]
    stranger = await desk.person()
    denied = await desk.act(stranger, added.json(), "add-documents", file_ids=[third])
    assert error_code(denied) == (404, "not_found")
    viewer = desk.workforce.caller(await desk.workforce.person(), VIEW)
    denied = await desk.act(viewer, added.json(), "add-documents", file_ids=[third])
    assert error_code(denied) == (403, "permission_denied")
    cancelled = await desk.act(person, added.json(), "cancel")
    late = await desk.act(person, cancelled.json(), "add-documents", file_ids=[third])
    assert error_code(late) == (409, "invalid_state_transition")


async def test_only_ones_own_uploads_for_it(desk: Desk, person: Person, approver: Person) -> None:
    annual, colleague = await desk.annual(), await desk.person()
    for paper in (
        await upload(desk, colleague),
        await upload(desk, person, "employees.paper"),
        str(uuid.uuid7()),
    ):
        refused = await desk.post(REQUESTS, person, asking(annual, 7, file_ids=[paper]))
        assert field_errors(refused) == {("file_ids", "invalid_reference")}
    taken = await upload(desk, person)
    await desk.asked(person, asking(annual, 7, file_ids=[taken]))
    refused = await desk.post(REQUESTS, person, asking(annual, 8, file_ids=[taken]))
    assert field_errors(refused) == {("file_ids", "invalid_reference")}


async def test_a_returned_leave_can_have_other_papers(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    first, second = [await upload(desk, person) for _ in range(2)]
    await desk.asked(person, asking(annual, 7, file_ids=[first]))
    await desk.decide(approver, "return")
    [returned] = (await desk.get("/api/v1/me/leave-requests", person))["items"]
    sent = await desk.act(person, returned, "resubmit", **asking(annual, 7, file_ids=[second]))
    assert names(sent.json()) == [second]
    assert not await opens(desk, approver, first)


async def test_hr_gives_an_entry_its_papers(desk: Desk, person: Person, hr: Caller) -> None:
    annual, paper = await desk.annual(), await upload(desk, hr)
    body = asking(annual, 0, reason="Synthetic reason", file_ids=[paper])
    entered = await desk.post(ENTRIES, hr, body | {"employee_id": str(person.employee_id)})
    assert names(entered.json()) == [paper]
    assert await opens(desk, person, paper)


async def test_the_audit_trail_never_says_what_leave_is_for(
    desk: Desk, person: Person, approver: Person
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(person, approver, asking(annual, 7, reason="Synthetic illness"))
    await desk.act(person, leave, "cancel", reason="Synthetic recovery")
    statement = select(AuditEvent).where(AuditEvent.entity_id == uuid.UUID(leave["id"]))
    events = (await desk.workforce.session.execute(statement)).scalars().all()
    assert events
    recorded = " ".join(str(event.changes) for event in events)
    assert "reason" in recorded
    assert "illness" not in recorded
    assert "recovery" not in recorded
