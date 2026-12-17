"""Who opens what came with a request, and what came of it (D-092, D-111). Files are rows without
bytes: uploads and downloads are the documents module's, with its tests."""

import uuid

from app.modules.approvals.interface import GENERIC_REQUEST
from app.modules.approvals.tests.support import Person
from app.modules.employee_services.permissions import FULFIL, VIEW
from app.modules.employee_services.tests.support import Counter
from app.shared.services.files.attachments import FileOwner, attach
from tests.support.access import Caller


async def test_what_came_of_it(counter: Counter, person: Person, worker: Caller) -> None:
    order, letter = await counter.order(person), await counter.upload(worker)
    assert not await counter.opens(person, letter)  # Nobody's yet but who uploaded it.
    await counter.done(worker, order, "complete", file_ids=[letter])
    stranger = await counter.agenda.person()
    elsewhere = await counter.worker(await counter.agenda.staff.department())
    doer = counter.agenda.caller(await counter.agenda.person(), FULFIL)
    for reader, may in (
        (person, True),
        (worker, True),
        (stranger, False),
        (elsewhere, False),
        (doer, False),  # Doing is not seeing: every role that does them has both.
    ):
        assert await counter.opens(reader, letter) is may


async def test_what_came_with_the_request(counter: Counter, person: Person, worker: Caller) -> None:
    """Whoever does it opens it, and nobody before it is approved, whatever else they do for the
    same person."""
    approver = await counter.agenda.person()
    await counter.order(person)
    service = await counter.service(approver)
    request = await counter.sent(person, service.request_type_id)
    paper = await counter.upload(person, "approvals.attachment")
    session = counter.agenda.session
    owner = FileOwner(counter.organization_id, GENERIC_REQUEST, uuid.UUID(request["id"]))
    await attach(
        session,
        owner,
        [uuid.UUID(paper)],
        uploaded_by=person.user_id,
        purpose="approvals.attachment",
    )
    await session.commit()
    assert not await counter.opens(worker, paper)
    await counter.decide(approver)
    await counter.follow()
    viewer = counter.agenda.caller(await counter.agenda.person(), VIEW)
    elsewhere = await counter.worker(await counter.agenda.staff.department())
    for reader, may in ((person, True), (worker, True), (viewer, True), (elsewhere, False)):
        assert await counter.opens(reader, paper) is may
