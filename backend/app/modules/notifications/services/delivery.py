"""The delivery job (D-091): sends pending email and push deliveries, one transaction each.

Each delivery is locked (`SKIP LOCKED`, so runs can overlap), sent, and committed before the next.
Email carries the type's preview and a link into the app; push the preview and the link. A failed
send is retried with the outbox's backoff, then left `failed`. A delivery that can't go anywhere,
such as to an inactive account, a user with no live device, or push with no gateway, is
`suppressed`. Delivery is at least once: a crash between sending and committing sends again.
"""

import logging
import smtplib
from datetime import UTC, datetime, timedelta
from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.i18n import translate
from app.modules.auth.interface import AuthSession
from app.modules.notifications.enums import Channel, DeliveryStatus
from app.modules.notifications.models import Notification, NotificationDelivery, PushDevice
from app.modules.notifications.services import rendering
from app.modules.notifications.services.push import PushGateway, PushMessage, PushUnavailableError
from app.modules.users.interface import contacts
from app.shared.services.email import Email, Mailer
from app.shared.services.jobs import JobContext, ScheduledJob
from app.shared.services.notification_types import NotificationRegistry
from app.shared.services.outbox_dispatcher import retry_delay

logger = logging.getLogger("ems.notifications")

BATCH_SIZE: Final = 100
MAX_ATTEMPTS: Final = 8
EMAIL: Final = "emails.notifications.notification"


class UndeliverableError(Exception):
    """Nothing to send to: the delivery is suppressed, not retried."""


async def deliver_due(
    context: JobContext,
    *,
    gateway: PushGateway | None = None,
    mailer: Mailer | None = None,
    now: datetime | None = None,
) -> int:
    """Sends up to a batch of due deliveries; returns how many it handled."""
    mailer = mailer or Mailer(context.settings)
    types = context.registry.notifications
    handled = 0
    for _ in range(BATCH_SIZE):
        async with context.sessions() as session:
            moment = now or datetime.now(UTC)
            found = await _lock_next(session, moment)
            if found is None:
                break
            delivery, notification = found
            delivery.attempts += 1
            try:
                if delivery.channel == Channel.EMAIL:
                    await _email(session, context, types, mailer, notification)
                else:
                    await _push(session, types, gateway, notification, moment)
            except UndeliverableError:
                delivery.status = DeliveryStatus.SUPPRESSED
            except (OSError, smtplib.SMTPException, PushUnavailableError) as error:
                _failed(delivery, type(error).__name__, moment)
            else:
                delivery.status = DeliveryStatus.SENT
                delivery.sent_at = moment
            await session.commit()
        handled += 1
    return handled


async def _lock_next(
    session: AsyncSession, now: datetime
) -> tuple[NotificationDelivery, Notification] | None:
    statement = (
        select(NotificationDelivery, Notification)
        .join(Notification, Notification.id == NotificationDelivery.notification_id)
        .where(
            NotificationDelivery.status == DeliveryStatus.PENDING,
            NotificationDelivery.available_at <= now,
        )
        .order_by(NotificationDelivery.available_at)
        .limit(1)
        .with_for_update(skip_locked=True, of=NotificationDelivery)
    )
    row = (await session.execute(statement)).first()
    return (row[0], row[1]) if row is not None else None


async def _email(
    session: AsyncSession,
    context: JobContext,
    types: NotificationRegistry,
    mailer: Mailer,
    notification: Notification,
) -> None:
    contact = (await contacts(session, [notification.recipient_user_id])).get(
        notification.recipient_user_id
    )
    if contact is None:
        raise UndeliverableError
    locale = contact.locale
    link = notification.link
    await mailer.send(
        Email(
            to=contact.email,
            locale=locale,
            subject=rendering.preview(types, notification.type_code, locale),
            paragraphs=(translate(f"{EMAIL}.body", locale),),
            action_label=translate(f"{EMAIL}.action", locale) if link else None,
            action_url=f"{context.settings.email_link_base_url}{link.lstrip('/')}"
            if link
            else None,
            template="notifications.notification",
        )
    )


async def _push(
    session: AsyncSession,
    types: NotificationRegistry,
    gateway: PushGateway | None,
    notification: Notification,
    now: datetime,
) -> None:
    if gateway is None:
        raise UndeliverableError
    statement = (
        select(PushDevice.token)
        .join(AuthSession, AuthSession.id == PushDevice.session_id)
        .where(
            PushDevice.user_id == notification.recipient_user_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
    )
    tokens = list((await session.execute(statement)).scalars())
    contact = (await contacts(session, [notification.recipient_user_id])).get(
        notification.recipient_user_id
    )
    if not tokens or contact is None:
        raise UndeliverableError
    title = rendering.preview(types, notification.type_code, contact.locale)
    await gateway.send(tokens, PushMessage(title=title, link=notification.link))


def _failed(delivery: NotificationDelivery, error: str, now: datetime) -> None:
    delivery.last_error = error
    if delivery.attempts >= MAX_ATTEMPTS:
        delivery.status = DeliveryStatus.FAILED
        logger.error("notification delivery failed", extra={"channel": delivery.channel})
    else:
        delivery.available_at = now + retry_delay(delivery.attempts)


async def _deliver(context: JobContext) -> int:
    # No push gateway is built in until the owner chooses one (Q-018).
    return await deliver_due(context)


DELIVERY_JOB: Final = ScheduledJob("notifications.deliver", timedelta(minutes=1), _deliver)
