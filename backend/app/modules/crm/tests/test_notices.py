"""Whom the CRM tells, and reminding them (D-091, D-122)."""

import string
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from sqlalchemy import select

from app.core.i18n import SUPPORTED_LOCALES, has_message, translate
from app.modules.crm.events import ACTIVITY_DUE, ActivityDue
from app.modules.crm.models import CrmActivity
from app.modules.crm.services import reminders
from app.modules.crm.services.reminders import remind_of_activities
from app.modules.crm.tests.support import (
    ACTIVITIES,
    CUSTOMERS,
    LEADS,
    OPPORTUNITIES,
    SalesOffice,
)
from app.modules.notifications.tests.support import told_about
from app.shared.models.outbox import OutboxEvent
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from app.shared.services.notification_types import Priority
from tests.support.access import Caller
from tests.support.events import event_of
from tests.support.jobs import dispatch

TYPES = {
    "crm.customer_assigned",
    "crm.lead_assigned",
    "crm.opportunity_assigned",
    "crm.activity_assigned",
    "crm.activity_due",
}
START = datetime(2030, 3, 6, 9, tzinfo=UTC)


def minutes(count: int) -> timedelta:
    return timedelta(minutes=count)


@pytest.mark.parametrize(
    ("url", "link"),
    [
        (CUSTOMERS, "/crm/customers"),
        (LEADS, "/crm/leads"),
        (OPPORTUNITIES, "/crm/opportunities"),
        (ACTIVITIES, "/crm/activities"),
    ],
)
async def test_tells_whoever_is_put_in_charge_by_somebody_else(
    client: httpx.AsyncClient,
    office: SalesOffice,
    manager: Caller,
    registry: ModuleRegistry,
    url: str,
    link: str,
) -> None:
    first, second = await office.person(), await office.person()
    await office.stages()
    customer = {"customer_id": str(await office.customer(first))}
    bodies: dict[str, dict[str, Any]] = {
        CUSTOMERS: {"name_en": "Synthetic record"},
        LEADS: {"subject": "Synthetic record", "company_name": "Synthetic"},
        OPPORTUNITIES: {"title": "Synthetic record"} | customer,
        ACTIVITIES: customer
        | {"kind": "call", "subject": "Synthetic record", "scheduled_at": START.isoformat()},
    }
    own = bodies[url] | ({"name_en": "Mine"} if url == CUSTOMERS else {})
    mine = await client.post(url, json=own, headers=manager.headers)
    body = bodies[url] | {"owner_user_id": str(first.user_id)}
    theirs = await client.post(url, json=body, headers=manager.headers)
    assert (mine.status_code, theirs.status_code) == (201, 201), theirs.text
    record_id = uuid.UUID(theirs.json()["id"])
    handed_on = {"version": 1, "owner_user_id": str(second.user_id)}
    await dispatch(office.session, registry)
    changed = await client.patch(f"{url}/{record_id}", json=handed_on, headers=manager.headers)
    assert changed.status_code == 200, changed.text
    await dispatch(office.session, registry)
    # Nobody is told what they did themselves.
    assert await told_about(office.session, uuid.UUID(mine.json()["id"])) == []
    told = await told_about(office.session, record_id)
    assert [each.recipient_user_id for each in told] == [first.user_id, second.user_id]
    assert {(each.link, each.params["name"]) for each in told} == {
        (f"{link}/{record_id}", "Synthetic record")
    }


async def test_a_record_handed_on_meanwhile_tells_only_the_last(
    client: httpx.AsyncClient, office: SalesOffice, manager: Caller, registry: ModuleRegistry
) -> None:
    lead_id = await office.lead(await office.person())
    first, second = await office.person(), await office.person()
    for version, person in enumerate((first, second), start=1):
        body = {"version": version, "owner_user_id": str(person.user_id)}
        await client.patch(f"{LEADS}/{lead_id}", json=body, headers=manager.headers)
    await dispatch(office.session, registry)
    told = await told_about(office.session, lead_id)
    assert [each.recipient_user_id for each in told] == [second.user_id]


async def times_told(office: SalesOffice, activity_id: uuid.UUID) -> list[datetime]:
    statement = select(OutboxEvent.payload).where(
        OutboxEvent.event_type == ACTIVITY_DUE.name, OutboxEvent.aggregate_id == activity_id
    )
    rows = (await office.session.execute(statement.order_by(OutboxEvent.id))).scalars()
    return [datetime.fromisoformat(payload["scheduled_at"]) for payload in rows]


async def test_reminds_once_for_each_time(office: SalesOffice, jobs: JobContext) -> None:
    activity_id = await office.activity(
        await office.person(), scheduled_at=START, remind_minutes_before=15
    )
    assert await remind_of_activities(jobs, START - minutes(16)) == 0
    assert await remind_of_activities(jobs, START - minutes(15)) == 1
    assert await remind_of_activities(jobs, START - minutes(14)) == 0
    activity = await office.reload(CrmActivity, activity_id)
    assert activity is not None
    # Not a change of it: whoever is editing it keeps the version they read.
    assert activity.version == 1
    later = START + timedelta(days=1)
    activity.scheduled_at = later
    await office.session.commit()
    assert await remind_of_activities(jobs, later - minutes(15)) == 1
    assert await times_told(office, activity_id) == [START, later]


async def test_reminds_of_nothing_else(office: SalesOffice, jobs: JobContext) -> None:
    owner = await office.person()
    for values in (
        {},  # Nobody asked for a reminder.
        {"remind_minutes_before": 15, "status": "done", "done_at": START},
        # It has begun: a reminder that was missed is worth nothing now.
        {"remind_minutes_before": 15, "scheduled_at": START - minutes(10)},
    ):
        await office.activity(owner, **({"scheduled_at": START} | values))
    assert await remind_of_activities(jobs, START - minutes(10)) == 0


async def test_goes_on_batch_after_batch_in_every_organization(
    office: SalesOffice,
    elsewhere: SalesOffice,
    jobs: JobContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(reminders, "BATCH_SIZE", 1)
    for each in (office, office, elsewhere):
        owner = await each.person()
        await each.activity(owner, scheduled_at=START, remind_minutes_before=5)
    assert await remind_of_activities(jobs, START - minutes(1)) == 3
    assert await remind_of_activities(jobs, START - minutes(1)) == 0


async def test_a_reminder_that_is_out_of_date_tells_nobody(
    office: SalesOffice, registry: ModuleRegistry
) -> None:
    owner = await office.person()
    planned = await office.activity(owner, scheduled_at=START)
    over = await office.activity(owner, scheduled_at=START, status="done", done_at=START)
    describe = registry.notifications.types["crm.activity_due"].describe

    async def told(activity_id: uuid.UUID, scheduled_at: datetime) -> set[uuid.UUID]:
        payload = ActivityDue(activity_id=activity_id, scheduled_at=scheduled_at)
        event = event_of(ACTIVITY_DUE, payload, organization_id=office.organization_id)
        message = await describe(office.session, event)
        return set(message.recipient_user_ids) if message else set()

    assert await told(planned, START) == {owner.user_id}
    assert await told(planned, START - minutes(60)) == set()
    assert await told(over, START) == set()
    assert await told(uuid.uuid7(), START) == set()


@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
def test_every_type_has_its_texts_and_the_preview_names_nothing(
    registry: ModuleRegistry, locale: str
) -> None:
    own = [k for k in registry.notifications.types.values() if k.module_id == "crm"]
    assert {kind.code for kind in own} == TYPES
    for kind in own:
        for part in ("title", "body", "preview"):
            assert has_message(kind.text_key(part), locale), kind.text_key(part)
        assert _placeholders(translate(kind.text_key("body"), locale)) == {"name"}
        # Email and push carry the preview (requirements §22).
        assert _placeholders(translate(kind.text_key("preview"), locale)) == set()
    reminder = registry.notifications.types["crm.activity_due"]
    assert (reminder.email, reminder.priority) == (False, Priority.HIGH)
    assert registry.scheduled_jobs["crm.remind_of_activities"].every == minutes(1)


def _placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}
