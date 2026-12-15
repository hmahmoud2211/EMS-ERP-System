"""Database rules of notifications, their deliveries, and devices (DATABASE_SCHEMA §10)."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.enums import Channel
from app.modules.notifications.models import (
    Notification,
    NotificationDelivery,
    NotificationTypeSetting,
    PushDevice,
)
from app.modules.notifications.tests.support import PLAIN, Members, configure, notification
from tests.support.constraints import violated_constraint

NOW = datetime.now(UTC)


async def test_one_notification_per_event_type_and_recipient(
    db_session: AsyncSession, members: Members
) -> None:
    user, event_id = await members.user(), uuid.uuid7()
    organization_id = members.organization_id
    await notification(db_session, organization_id, user.id, event_id=event_id)
    again = Notification(
        organization_id=organization_id,
        recipient_user_id=user.id,
        event_id=event_id,
        type_code=PLAIN.code,
        priority="normal",
    )
    assert (
        await violated_constraint(db_session, again)
        == "uq_notifications_event_id_type_code_recipient_user_id"
    )


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"priority": "urgent"}, "ck_notifications_priority"),
        ({"params": ["SYN"]}, "ck_notifications_params_object"),
    ],
)
async def test_notification_rules(
    db_session: AsyncSession, members: Members, overrides: dict[str, Any], constraint: str
) -> None:
    values = {"priority": "normal", "type_code": PLAIN.code, "event_id": uuid.uuid7()} | overrides
    user = await members.user()
    row = Notification(organization_id=members.organization_id, recipient_user_id=user.id, **values)
    assert await violated_constraint(db_session, row) == constraint


@pytest.mark.parametrize(
    ("overrides", "constraint"),
    [
        ({"channel": "sms"}, "ck_notification_deliveries_channel"),
        ({"status": "lost"}, "ck_notification_deliveries_status"),
        ({"status": "sent"}, "ck_notification_deliveries_sent_at_matches"),
        ({"sent_at": NOW}, "ck_notification_deliveries_sent_at_matches"),
        ({"channel": "email"}, "uq_notification_deliveries_notification_id_channel"),
    ],
)
async def test_delivery_rules(
    db_session: AsyncSession, members: Members, overrides: dict[str, Any], constraint: str
) -> None:
    user = await members.user()
    row = await notification(
        db_session, members.organization_id, user.id, channels=(Channel.EMAIL,)
    )
    delivery = NotificationDelivery(**({"notification_id": row.id, "channel": "push"} | overrides))
    assert await violated_constraint(db_session, delivery) == constraint


async def test_one_setting_per_organization_and_type(
    db_session: AsyncSession, members: Members
) -> None:
    await configure(db_session, members.organization_id, PLAIN)
    again = NotificationTypeSetting(
        organization_id=members.organization_id,
        type_code=PLAIN.code,
        enabled=True,
        email_enabled=True,
        push_enabled=True,
    )
    assert (
        await violated_constraint(db_session, again)
        == "uq_notification_type_settings_organization_id_type_code"
    )


async def test_a_device_belongs_to_a_session(db_session: AsyncSession, members: Members) -> None:
    user = await members.user()
    device = PushDevice(user_id=user.id, session_id=uuid.uuid7(), platform="ios", token="synthetic")
    assert (
        await violated_constraint(db_session, device) == "fk_push_devices_session_id_auth_sessions"
    )
