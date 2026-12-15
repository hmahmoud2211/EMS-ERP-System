"""The delivery job (D-091): email through Mailpit, push through a fake gateway.

Nothing a notification stores may leave the app: every check of a sent message looks for
`REFERENCE`, the stored value.
"""

import logging
import smtplib
import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from functools import partial

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.modules.access.tests.factories import AccessFactories
from app.modules.auth.interface import AuthSession
from app.modules.notifications.enums import Channel, DeliveryStatus, PushPlatform
from app.modules.notifications.models import NotificationDelivery, PushDevice
from app.modules.notifications.services.delivery import (
    DELIVERY_JOB,
    MAX_ATTEMPTS,
    deliver_due,
)
from app.modules.notifications.services.push import PushMessage, PushUnavailableError
from app.modules.notifications.tests.support import (
    REFERENCE,
    Members,
    deliveries,
    notification,
)
from app.modules.users.interface import UserStatus
from app.shared.registries import ModuleRegistry
from app.shared.services.email import Email, Mailer
from app.shared.services.jobs import JobContext
from app.shared.services.outbox_dispatcher import retry_delay
from tests.support.jobs import job_sessions
from tests.support.mailpit import emails_to, only_email_to
from tests.support.purge import purge

EMAIL, PUSH = Channel.EMAIL, Channel.PUSH
ASSIGNED = "approvals.task_assigned"


@pytest.fixture
def context(settings: Settings, db_session: AsyncSession, registry: ModuleRegistry) -> JobContext:
    return JobContext(job_sessions(db_session), registry, settings)


class FakeMailer(Mailer):
    """Keeps the emails, or refuses them as a broken server would."""

    def __init__(self, settings: Settings, error: Exception | None = None) -> None:
        super().__init__(settings)
        self.error = error
        self.sent: list[Email] = []

    async def send(self, email: Email) -> None:
        if self.error is not None:
            raise self.error
        self.sent.append(email)


class FakeGateway:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.sent: list[tuple[set[str], PushMessage]] = []

    async def send(self, tokens: Sequence[str], message: PushMessage) -> None:
        if self.error is not None:
            raise self.error
        self.sent.append((set(tokens), message))


async def _delivery(
    session: AsyncSession, notification_id: uuid.UUID, channel: Channel
) -> NotificationDelivery:
    return (await deliveries(session, notification_id))[channel]


async def _device(session: AsyncSession, user_id: uuid.UUID, **state: datetime | str) -> str:
    """A device of a new session of the user; `state` ends the session."""
    now = datetime.now(UTC)
    values: dict[str, datetime | str] = {
        "last_seen_at": now,
        "expires_at": now + timedelta(days=1),
    }
    owner = AuthSession(id=uuid.uuid7(), user_id=user_id, **(values | state))
    session.add(owner)
    await session.flush()
    token = f"SyntheticPushToken[{uuid.uuid7().hex}]"
    session.add(
        PushDevice(user_id=user_id, session_id=owner.id, platform=PushPlatform.IOS, token=token)
    )
    await session.commit()
    return token


@pytest.mark.parametrize(
    ("locale", "subject", "words"),
    [
        (None, "A request is waiting for your approval", "Sign in to the app"),
        ("ar", "لديك طلب في انتظار اعتمادك", "سجّل الدخول"),
    ],
    ids=["en", "ar"],
)
async def test_an_email_shows_the_preview_and_a_link_only(
    db_session: AsyncSession,
    context: JobContext,
    members: Members,
    locale: str | None,
    subject: str,
    words: str,
) -> None:
    user = await members.user(preferred_locale=locale)
    task_id = uuid.uuid7()
    row = await notification(
        db_session,
        members.organization_id,
        user.id,
        channels=(EMAIL,),
        type_code=ASSIGNED,
        link=f"/requests/tasks/{task_id}",
    )
    assert await DELIVERY_JOB.run(context) == 1
    email = await only_email_to(user.email)
    assert (email.subject, email.language) == (subject, locale or "en")
    assert words in email.text
    assert email.link() == f"emserp://requests/tasks/{task_id}"
    for part in (email.subject, email.text, email.html):
        assert REFERENCE not in part
    delivery = await _delivery(db_session, row.id, EMAIL)
    assert (delivery.status, delivery.attempts, delivery.last_error) == ("sent", 1, None)
    assert delivery.sent_at is not None
    assert await DELIVERY_JOB.run(context) == 0
    assert len(await emails_to(user.email)) == 1


async def test_an_email_without_a_route_has_no_link(
    db_session: AsyncSession, context: JobContext, members: Members
) -> None:
    user, mailer = await members.user(), FakeMailer(context.settings)
    await notification(db_session, members.organization_id, user.id, channels=(EMAIL,))
    await deliver_due(context, mailer=mailer)
    (email,) = mailer.sent
    assert (email.to, email.action_url, email.action_label) == (user.email, None, None)
    assert email.subject == "You have a new notification"


@pytest.mark.parametrize(
    "error",
    [ConnectionRefusedError("synthetic"), smtplib.SMTPServerDisconnected("synthetic")],
    ids=["connection", "smtp"],
)
async def test_a_failed_email_waits_and_then_gives_up(
    db_session: AsyncSession,
    context: JobContext,
    members: Members,
    caplog: pytest.LogCaptureFixture,
    error: Exception,
) -> None:
    user = await members.user()
    row = await notification(db_session, members.organization_id, user.id, channels=(EMAIL,))
    broken, now = FakeMailer(context.settings, error), datetime.now(UTC)
    attempt = partial(deliver_due, context, mailer=broken)
    for number in range(1, MAX_ATTEMPTS):
        assert await attempt(now=now) == 1
        delivery = await _delivery(db_session, row.id, EMAIL)
        assert (delivery.status, delivery.attempts) == ("pending", number)
        assert delivery.last_error == type(error).__name__
        assert delivery.available_at == now + retry_delay(number)
        # Not before its time.
        assert await attempt(now=now) == 0
        now = delivery.available_at
    with caplog.at_level(logging.ERROR, logger="ems.notifications"):
        assert await attempt(now=now) == 1
    delivery = await _delivery(db_session, row.id, EMAIL)
    assert (delivery.status, delivery.attempts, delivery.sent_at) == ("failed", MAX_ATTEMPTS, None)
    assert await attempt(now=now + timedelta(days=1)) == 0
    (record,) = [r for r in caplog.records if r.name == "ems.notifications"]
    assert user.email not in str(record.__dict__)


async def test_one_failure_does_not_hold_back_the_next(
    db_session: AsyncSession, context: JobContext, members: Members
) -> None:
    """Each delivery commits on its own."""
    first, second = await members.user(), await members.user()
    for user in (first, second):
        await notification(db_session, members.organization_id, user.id, channels=(EMAIL,))

    class Picky(FakeMailer):
        async def send(self, email: Email) -> None:
            self.error = OSError("synthetic") if email.to == first.email else None
            await super().send(email)

    mailer = Picky(context.settings)
    assert await deliver_due(context, mailer=mailer) == 2
    assert [email.to for email in mailer.sent] == [second.email]


async def test_a_recipient_suspended_since_gets_nothing(
    db_session: AsyncSession, context: JobContext, members: Members
) -> None:
    user, mailer, gateway = await members.user(), FakeMailer(context.settings), FakeGateway()
    await _device(db_session, user.id)
    row = await notification(db_session, members.organization_id, user.id, channels=(EMAIL, PUSH))
    user.status = UserStatus.SUSPENDED
    await db_session.commit()
    assert await deliver_due(context, mailer=mailer, gateway=gateway) == 2
    assert (mailer.sent, gateway.sent) == ([], [])
    statuses = {d.status for d in (await deliveries(db_session, row.id)).values()}
    assert statuses == {DeliveryStatus.SUPPRESSED}


async def test_push_is_suppressed_without_a_gateway(
    db_session: AsyncSession, context: JobContext, members: Members
) -> None:
    """None is built in until the owner chooses one (Q-018)."""
    user = await members.user()
    await _device(db_session, user.id)
    row = await notification(db_session, members.organization_id, user.id, channels=(PUSH,))
    assert await DELIVERY_JOB.run(context) == 1
    delivery = await _delivery(db_session, row.id, PUSH)
    assert (delivery.status, delivery.sent_at) == (DeliveryStatus.SUPPRESSED, None)


async def test_push_reaches_the_users_live_devices_with_the_preview_only(
    db_session: AsyncSession, context: JobContext, members: Members
) -> None:
    user, colleague = await members.user(preferred_locale="ar"), await members.user()
    now, gateway, task_id = datetime.now(UTC), FakeGateway(), uuid.uuid7()
    live = {await _device(db_session, user.id), await _device(db_session, user.id)}
    await _device(db_session, user.id, revoked_at=now, revoked_reason="logout")
    await _device(db_session, user.id, expires_at=now - timedelta(minutes=1))
    await _device(db_session, colleague.id)
    link = f"/requests/tasks/{task_id}"
    row = await notification(
        db_session,
        members.organization_id,
        user.id,
        channels=(PUSH,),
        type_code=ASSIGNED,
        link=link,
    )
    assert await deliver_due(context, gateway=gateway) == 1
    ((tokens, message),) = gateway.sent
    assert tokens == live
    assert message == PushMessage(title="لديك طلب في انتظار اعتمادك", link=link)
    assert REFERENCE not in str(message)
    assert (await _delivery(db_session, row.id, PUSH)).status == DeliveryStatus.SENT


async def test_push_without_a_live_device_is_suppressed_and_a_refusal_retried(
    db_session: AsyncSession, context: JobContext, members: Members
) -> None:
    without, refused = await members.user(), await members.user()
    await _device(db_session, refused.id)
    rows = [
        await notification(db_session, members.organization_id, user.id, channels=(PUSH,))
        for user in (without, refused)
    ]
    gateway = FakeGateway(PushUnavailableError("synthetic"))
    assert await deliver_due(context, gateway=gateway) == 2
    first, second = [await _delivery(db_session, row.id, PUSH) for row in rows]
    assert first.status == DeliveryStatus.SUPPRESSED
    assert (second.status, second.last_error) == ("pending", "PushUnavailableError")


async def test_runs_can_overlap(
    settings: Settings, registry: ModuleRegistry, db_engine: AsyncEngine
) -> None:
    """Real commits on two connections: a delivery that another run holds is skipped."""
    sessions = async_sessionmaker(db_engine, expire_on_commit=False, autoflush=False)
    factories = AccessFactories()
    async with sessions() as setup:
        organization = await factories.organization_with_access(setup)
        user = await Members(setup, factories, organization).user()
        row = await notification(setup, organization.organization_id, user.id, channels=(EMAIL,))
    context, mailer = JobContext(sessions, registry, settings), FakeMailer(settings)
    try:
        async with sessions() as other_run:
            await other_run.execute(
                select(NotificationDelivery)
                .where(NotificationDelivery.notification_id == row.id)
                .with_for_update()
            )
            assert await deliver_due(context, mailer=mailer) == 0
            await other_run.rollback()
        assert await deliver_due(context, mailer=mailer) == 1
        assert [email.to for email in mailer.sent] == [user.email]
    finally:
        await purge(sessions, organization.organization_id, [organization.user_id, user.id])
