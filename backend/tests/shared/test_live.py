"""Live messages: kept until the commit, then published on the user's Redis channel (D-091)."""

import json
import logging
import uuid
from datetime import datetime

import pytest
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.redis import create_redis
from app.shared.services.live import (
    LiveMessage,
    RedisLivePublisher,
    publish_after_commit,
    take,
    user_channel,
)


def _message(user_id: uuid.UUID | None = None, **data: str) -> LiveMessage:
    return LiveMessage(user_id or uuid.uuid7(), uuid.uuid7(), "tests.changed", dict(data))


async def test_messages_wait_on_the_session_until_taken(db_session: AsyncSession) -> None:
    first, second = _message(), _message()
    assert take(db_session) == []
    publish_after_commit(db_session, first)
    publish_after_commit(db_session, second)
    assert take(db_session) == [first, second]
    assert take(db_session) == []


def test_the_envelope_names_the_organization_and_never_the_user() -> None:
    message = _message(widget_id="synthetic")
    envelope = message.envelope()
    assert set(envelope) == {"id", "type", "data", "sent_at"}
    assert envelope["type"] == "tests.changed"
    assert envelope["data"] == {
        "organization_id": str(message.organization_id),
        "widget_id": "synthetic",
    }
    assert str(message.user_id) not in json.dumps(envelope)
    assert envelope["sent_at"].endswith("Z")
    assert datetime.fromisoformat(envelope["sent_at"]).tzinfo is not None
    assert uuid.UUID(envelope["id"]).version == 7
    account = LiveMessage(uuid.uuid7(), None, "tests.changed")
    assert account.envelope()["data"] == {"organization_id": None}


def test_a_channel_belongs_to_one_user_and_deployment() -> None:
    user_id = uuid.uuid7()
    assert user_channel("staging", user_id) == f"staging:live:user:{user_id}"
    assert user_channel("", user_id) == f"live:user:{user_id}"


async def test_each_message_reaches_its_users_channel_only(settings: Settings) -> None:
    mine, theirs = _message(note="mine"), _message(note="theirs")
    namespace = settings.rate_limit_namespace
    redis = create_redis(settings)
    try:
        async with redis.pubsub(ignore_subscribe_messages=True) as pubsub:
            await pubsub.subscribe(user_channel(namespace, mine.user_id))
            await RedisLivePublisher(redis, namespace).publish([theirs, mine])
            received = None
            while received is None:
                received = await pubsub.get_message(timeout=5)
            assert json.loads(received["data"])["data"]["note"] == "mine"
            assert await pubsub.get_message(timeout=0.2) is None
    finally:
        await redis.aclose()


async def test_redis_being_down_loses_the_message_quietly(caplog: pytest.LogCaptureFixture) -> None:
    """The work is committed already: the app refetches when it reconnects."""
    unreachable = Redis(host="127.0.0.1", port=1)
    message = _message(note="synthetic")
    with caplog.at_level(logging.WARNING, logger="ems.live"):
        await RedisLivePublisher(unreachable, "test").publish([message])
    await unreachable.aclose()
    (record,) = [r for r in caplog.records if r.name == "ems.live"]
    assert record.getMessage() == "live message not published"
    assert str(message.user_id) not in str(record.__dict__)
