"""The hourly job that closes the days that are over and records absences, and the notice that
follows (D-104). Everybody works 08:00 to 16:00 in Cairo, Sunday to Thursday."""

from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.i18n import SUPPORTED_LOCALES, has_message, translate
from app.modules.approvals.tests.support import Person
from app.modules.attendance.events import DAY_LEFT_OPEN
from app.modules.attendance.models import AttendanceRecord
from app.modules.attendance.permissions import MODULE_ID
from app.modules.attendance.services import closing
from app.modules.attendance.services.closing import CLOSING_JOB, close_days
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.attendance.tests.timeclock import CORRECTIONS, Timeclock, stay
from app.modules.employees.tests.factories import suspend
from app.modules.notifications.tests.support import told_about
from app.shared.models.outbox import OutboxEvent
from app.shared.registries import ModuleRegistry, get_registry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.jobs import JobContext
from tests.support.http import app_of
from tests.support.jobs import dispatch, job_sessions


@pytest.fixture
async def person(workforce: Workforce) -> Person:
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), day(-60))
    return person


@pytest.fixture
def registry(timeclock: Timeclock) -> ModuleRegistry:
    return get_registry(app_of(timeclock.client))


@pytest.fixture
def context(timeclock: Timeclock, registry: ModuleRegistry, settings: Settings) -> JobContext:
    return JobContext(job_sessions(timeclock.workforce.session), registry, settings)


async def recorded(workforce: Workforce, person: Person) -> dict[int, str]:
    """The status of every recorded day, by its number."""
    workforce.session.expire_all()
    columns = (AttendanceRecord.work_date, AttendanceRecord.status)
    statement = select(*columns).where(AttendanceRecord.employee_id == person.employee_id)
    rows = await workforce.session.execute(statement.order_by(AttendanceRecord.work_date))
    return {(on - day(0)).days: status for on, status in rows}


def test_it_runs_every_hour(registry: ModuleRegistry) -> None:
    assert CLOSING_JOB.every == timedelta(hours=1)
    assert registry.scheduled_jobs[CLOSING_JOB.name] is CLOSING_JOB


async def test_a_day_closes_once_nobody_can_check_out_of_it(
    timeclock: Timeclock, person: Person, context: JobContext
) -> None:
    colleague = await timeclock.workforce.person()
    await timeclock.checked(person, "0 08:00", "0 16:00")
    await timeclock.checked(colleague, "0 12:30")
    assert await close_days(context, at("1 03:59")) == 0
    # The person's plan ends at 16:00, so theirs closes 12 hours later.
    assert await close_days(context, at("1 04:00")) == 1
    assert (await timeclock.record(person)).closed_at == at("1 04:00")
    assert (await timeclock.record(colleague)).closed_at is None
    assert await close_days(context, at("1 04:30")) == 1
    assert (await timeclock.record(colleague)).status == "incomplete"
    assert await close_days(context, at("2 12:00")) == 0


async def test_more_than_one_batch(
    timeclock: Timeclock, person: Person, context: JobContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(closing, "BATCH_SIZE", 2)
    for number in range(5):
        await timeclock.checked(person, f"{number} 08:00", f"{number} 16:00")
    assert await close_days(context, at("6 12:00")) == 5


async def test_no_absences_until_the_organization_chooses_a_day(
    timeclock: Timeclock, person: Person, context: JobContext
) -> None:
    assert await close_days(context, at("3 12:00")) == 0
    assert await recorded(timeclock.workforce, person) == {}


async def test_absences_from_the_day_they_chose(
    timeclock: Timeclock, person: Person, context: JobContext
) -> None:
    await timeclock.settings(absences_from=day(1))
    await timeclock.checked(person, "2 08:00", "2 16:00")
    assert await close_days(context, at("2 03:59")) == 0
    assert await close_days(context, at("2 04:00")) == 1  # The Monday, and not the Sunday.
    assert await recorded(timeclock.workforce, person) == {1: "absent", 2: "present"}
    absence = await timeclock.record(person, 1)
    assert (absence.closed_at, absence.planned_minutes) == (at("2 04:00"), 480)
    # The weekend is nobody's absence, and the last three days are looked at again.
    assert await close_days(context, at("7 12:00")) == 2  # The Tuesday's closing, and Thursday.
    assert await recorded(timeclock.workforce, person) == {1: "absent", 2: "present", 4: "absent"}
    assert await close_days(context, at("7 13:00")) == 0


async def test_who_is_never_absent(
    timeclock: Timeclock, person: Person, context: JobContext, workforce: Workforce
) -> None:
    """Whoever nothing is planned for, whoever is suspended, and whoever wasn't employed."""
    await timeclock.settings(absences_from=day(0))
    nothing_planned, suspended, away = await workforce.people(3)
    for someone in (suspended, away):
        await workforce.assigned(someone, await workforce.week(), day(0))
    await suspend(workforce.session, suspended.employee_id)
    await workforce.session.commit()
    await workforce.given(away, None, day(0))
    assert await close_days(context, at("1 04:00")) == 1
    assert await recorded(workforce, person) == {0: "absent"}
    for someone in (nothing_planned, suspended, away):
        assert await recorded(workforce, someone) == {}


async def test_an_organization_without_the_module(
    timeclock: Timeclock, person: Person, context: JobContext, registry: ModuleRegistry
) -> None:
    """Its absences aren't recorded. What was recorded before still closes."""
    await timeclock.settings(absences_from=day(0))
    await timeclock.checked(person, "0 08:00", "0 16:00")
    flag = FeatureFlagDefinition(f"module.{MODULE_ID}", default=False)
    registry.feature_flags[flag.key] = flag
    assert await close_days(context, at("2 12:00")) == 1
    assert await recorded(timeclock.workforce, person) == {0: "present"}


async def test_an_absence_is_corrected_like_any_day(
    timeclock: Timeclock, person: Person, context: JobContext
) -> None:
    await timeclock.settings(absences_from=day(0))
    await close_days(context, at("1 12:00"))
    timeclock.now = at("1 12:00")
    await timeclock.approved_by()
    body = {"work_date": str(day(0)), "stays": [stay("0 08:00", "0 16:00")], "reason": "Synthetic"}
    assert (await timeclock.post(CORRECTIONS, person, body)).status_code == 201
    assert await recorded(timeclock.workforce, person) == {0: "present"}


async def test_an_offline_check_in_takes_an_absence_back(
    timeclock: Timeclock, person: Person, context: JobContext
) -> None:
    """Their phone had no connection all day."""
    await timeclock.settings(absences_from=day(0))
    await close_days(context, at("1 12:00"))
    timeclock.now = at("1 13:00")
    arrived = await timeclock.check(person, "in", occurred_at=at("0 08:00").isoformat())
    assert arrived.status_code == 200, arrived.text
    left = await timeclock.check(person, "out", occurred_at=at("0 16:00").isoformat())
    assert left.status_code == 200, left.text
    assert await recorded(timeclock.workforce, person) == {0: "present"}


async def test_whoever_did_not_check_out_is_told(
    timeclock: Timeclock, person: Person, context: JobContext, registry: ModuleRegistry
) -> None:
    await timeclock.checked(person, "0 08:00")
    await close_days(context, at("1 12:00"))
    await dispatch(timeclock.workforce.session, registry)
    session, record = timeclock.workforce.session, await timeclock.record(person)
    [told] = await told_about(session, record.id)
    assert (told.recipient_user_id, told.type_code) == (
        person.user_id,
        "attendance.day_left_open",
    )
    assert (told.link, told.params) == ("/attendance", {"date": str(day(0))})


async def test_they_are_told_once(
    timeclock: Timeclock, person: Person, context: JobContext, registry: ModuleRegistry
) -> None:
    """The next check-in closes the day before, unless the job has."""
    await timeclock.checked(person, "0 08:00")
    await close_days(context, at("1 06:00"))
    await timeclock.checked(person, "1 08:00")
    await dispatch(timeclock.workforce.session, registry)
    record = await timeclock.record(person)
    assert record.closed_at == at("1 06:00")
    assert len(await told_about(timeclock.workforce.session, record.id)) == 1


async def test_nobody_is_told_of_what_is_settled_meanwhile(
    timeclock: Timeclock, person: Person, context: JobContext, registry: ModuleRegistry
) -> None:
    """Their phone sent the check-out before the notice went out."""
    await timeclock.checked(person, "0 08:00")
    await close_days(context, at("1 12:00"))
    timeclock.now = at("1 12:05")
    late = await timeclock.check(person, "out", occurred_at=at("0 16:00").isoformat())
    assert late.status_code == 200, late.text
    await dispatch(timeclock.workforce.session, registry)
    record = await timeclock.record(person)
    assert await told_about(timeclock.workforce.session, record.id) == []


async def test_a_day_that_is_complete_says_nothing(
    timeclock: Timeclock, person: Person, context: JobContext
) -> None:
    await timeclock.settings(absences_from=day(1))
    await timeclock.checked(person, "0 08:00", "0 16:00")
    await close_days(context, at("2 12:00"))
    events = select(func.count()).where(OutboxEvent.event_type == DAY_LEFT_OPEN.name)
    assert await timeclock.workforce.session.scalar(events) == 0


@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
def test_the_notice_has_its_texts_and_its_preview_names_nothing(
    registry: ModuleRegistry, locale: str
) -> None:
    [kind] = [k for k in registry.notifications.types.values() if k.module_id == MODULE_ID]
    for part in ("title", "body", "preview"):
        assert has_message(kind.text_key(part), locale), kind.text_key(part)
    assert "{date}" in translate(kind.text_key("body"), locale)
    # Email and push carry the preview (requirements §22).
    assert "{" not in translate(kind.text_key("preview"), locale)
