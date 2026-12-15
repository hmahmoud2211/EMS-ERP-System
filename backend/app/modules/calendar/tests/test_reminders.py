"""Reminders: once per start, from `remind_minutes_before` it (D-093)."""

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.modules.calendar.enums import EventStatus
from app.modules.calendar.events import COMING_UP
from app.modules.calendar.services import reminders
from app.modules.calendar.services.reminders import remind_of_events
from app.modules.calendar.tests.support import Agenda
from app.shared.models.outbox import OutboxEvent
from app.shared.services.jobs import JobContext

START = datetime(2030, 3, 6, 9, tzinfo=UTC)


def minutes(count: int) -> timedelta:
    return timedelta(minutes=count)


async def starts_told(agenda: Agenda, event_id: uuid.UUID) -> list[datetime]:
    statement = select(OutboxEvent.payload).where(
        OutboxEvent.event_type == COMING_UP.name, OutboxEvent.aggregate_id == event_id
    )
    rows = (await agenda.session.execute(statement.order_by(OutboxEvent.id))).scalars()
    return [datetime.fromisoformat(payload["starts_at"]) for payload in rows]


async def test_reminds_once_from_the_minute_it_is_due(agenda: Agenda, jobs: JobContext) -> None:
    updated_at = datetime(2026, 1, 5, tzinfo=UTC)
    event_id = await agenda.event(
        await agenda.person(), starts_at=START, remind_minutes_before=15, updated_at=updated_at
    )
    assert await remind_of_events(jobs, START - minutes(16)) == 0
    assert await remind_of_events(jobs, START - minutes(15)) == 1
    assert await remind_of_events(jobs, START - minutes(14)) == 0
    assert await starts_told(agenda, event_id) == [START]
    event = await agenda.reload(event_id)
    # Not a change of the event: whoever is editing it keeps the version they read.
    assert (event.version, event.updated_at) == (1, updated_at)


async def test_a_new_time_is_a_new_reminder(agenda: Agenda, jobs: JobContext) -> None:
    event_id = await agenda.event(await agenda.person(), starts_at=START, remind_minutes_before=15)
    await remind_of_events(jobs, START - minutes(10))
    event, later = await agenda.reload(event_id), START + timedelta(days=1)
    event.starts_at, event.ends_at = later, later + minutes(60)
    await agenda.session.commit()
    assert await remind_of_events(jobs, START) == 0
    assert await remind_of_events(jobs, later - minutes(15)) == 1
    assert await starts_told(agenda, event_id) == [START, later]


async def test_says_nothing_of_the_others(agenda: Agenda, jobs: JobContext) -> None:
    organizer = await agenda.person()
    for values in (
        {},  # Nobody asked for a reminder.
        {"remind_minutes_before": 15, "status": EventStatus.CANCELLED},
        # It has begun: a reminder that was missed is worth nothing now.
        {"remind_minutes_before": 15, "starts_at": START - minutes(10)},
        {"remind_minutes_before": 0},
    ):
        await agenda.event(organizer, **({"starts_at": START} | values))
    assert await remind_of_events(jobs, START - minutes(10)) == 0


async def test_goes_on_batch_after_batch_in_every_organization(
    agenda: Agenda, elsewhere: Agenda, jobs: JobContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(reminders, "BATCH_SIZE", 2)
    ids = []
    for each in (agenda, agenda, agenda, elsewhere):
        organizer = await each.person()
        ids.append(await each.event(organizer, starts_at=START, remind_minutes_before=5))
    assert await remind_of_events(jobs, START - minutes(1)) == 4
    for event_id in ids:
        assert await starts_told(agenda, event_id) == [START]
    assert await remind_of_events(jobs, START - minutes(1)) == 0


def test_the_worker_runs_it_every_minute(jobs: JobContext) -> None:
    job = jobs.registry.scheduled_jobs["calendar.remind_of_events"]
    assert job.every == minutes(1)
