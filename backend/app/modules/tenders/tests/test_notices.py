"""Whom the module tells (D-129): whoever is put in charge of a tender by somebody else, and its
owner before a deadline of a pending tender, once for each time."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy import select

from app.modules.notifications.tests.support import told_about
from app.modules.tenders.enums import TenderStatus
from app.modules.tenders.events import DEADLINE_DUE
from app.modules.tenders.services.reminders import remind_of_deadlines
from app.modules.tenders.tests.support import TENDERS, Tendering
from app.shared.models.outbox import OutboxEvent
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from tests.support.access import Caller
from tests.support.jobs import dispatch

START = datetime(2030, 3, 6, 9, tzinfo=UTC)


def minutes(count: int) -> timedelta:
    return timedelta(minutes=count)


async def times_told(tendering: Tendering, deadline_id: uuid.UUID) -> list[datetime]:
    statement = select(OutboxEvent.payload).where(
        OutboxEvent.event_type == DEADLINE_DUE.name, OutboxEvent.aggregate_id == deadline_id
    )
    rows = (await tendering.session.execute(statement.order_by(OutboxEvent.id))).scalars()
    return [datetime.fromisoformat(payload["due_at"]) for payload in rows]


async def test_tells_whoever_is_put_in_charge_by_somebody_else(
    client: httpx.AsyncClient, tendering: Tendering, manager: Caller, registry: ModuleRegistry
) -> None:
    first, second = await tendering.person(), await tendering.person()
    body = {
        "kind": "rfq",
        "customer_id": str(await tendering.office.customer(first)),
        "title": "Synthetic chillers",
        "currency_code": "EGP",
        "submission_due_at": START.isoformat(),
    }
    mine = await client.post(TENDERS, json=body, headers=manager.headers)
    theirs = await client.post(
        TENDERS, json=body | {"owner_user_id": str(first.user_id)}, headers=manager.headers
    )
    assert (mine.status_code, theirs.status_code) == (201, 201), theirs.text
    tender_id = uuid.UUID(theirs.json()["id"])
    await dispatch(tendering.session, registry)
    handed_on = {"version": 1, "owner_user_id": str(second.user_id)}
    changed = await client.patch(f"{TENDERS}/{tender_id}", json=handed_on, headers=manager.headers)
    assert changed.status_code == 200, changed.text
    await dispatch(tendering.session, registry)
    assert await told_about(tendering.session, uuid.UUID(mine.json()["id"])) == []
    told = await told_about(tendering.session, tender_id)
    assert [each.recipient_user_id for each in told] == [first.user_id, second.user_id]
    number = theirs.json()["number"]
    assert {(each.link, each.params["name"]) for each in told} == {
        (f"/tenders/{tender_id}", f"{number} · Synthetic chillers")
    }


async def test_reminds_the_owner_once_for_each_time(
    tendering: Tendering, jobs: JobContext, registry: ModuleRegistry
) -> None:
    owner = await tendering.person()
    tender_id = await tendering.tender(owner, submission_due_at=START + timedelta(days=30))
    deadline_id = await tendering.deadline(tender_id, due_at=START, remind_minutes_before=60)
    assert await remind_of_deadlines(jobs, START - minutes(61)) == 0
    assert await remind_of_deadlines(jobs, START - minutes(60)) == 1
    assert await remind_of_deadlines(jobs, START - minutes(59)) == 0
    [deadline] = [each for each in await tendering.deadlines(tender_id) if each.id == deadline_id]
    # Not a change of it: whoever is editing it keeps the version they read.
    assert deadline.version == 1
    later = START + timedelta(days=1)
    deadline.due_at = later
    await tendering.session.commit()
    assert await remind_of_deadlines(jobs, later - minutes(60)) == 1
    assert await times_told(tendering, deadline_id) == [START, later]
    await dispatch(tendering.session, registry)
    told = await told_about(tendering.session, tender_id)
    # The first reminder is out of date: the deadline moved since.
    assert [(each.recipient_user_id, each.link) for each in told] == [
        (owner.user_id, f"/tenders/{tender_id}")
    ]


async def test_reminds_only_of_what_the_tender_still_waits_for(
    tendering: Tendering, jobs: JobContext
) -> None:
    owner = await tendering.person()
    reminded: dict[str, Any] = {"submission_due_at": START, "submission_remind_minutes_before": 60}
    # Handed in: its submission deadline no longer matters, its bid opening does.
    handed_in = await tendering.tender(owner, TenderStatus.SUBMITTED, **reminded, handed_in=True)
    await tendering.deadline(handed_in, kind="bid_opening", due_at=START, remind_minutes_before=60)
    for status in (TenderStatus.AWARDED, TenderStatus.DECLINED):
        closed = await tendering.tender(owner, status, **reminded)
        await tendering.deadline(closed, due_at=START, remind_minutes_before=60)
    open_one = await tendering.tender(owner, **reminded)
    assert await remind_of_deadlines(jobs, START - minutes(30)) == 2
    kinds = []
    for tender_id in (handed_in, open_one):
        deadlines = await tendering.deadlines(tender_id)
        kinds += [each.kind for each in deadlines if each.reminded_for is not None]
    assert sorted(kinds) == ["bid_opening", "submission"]
